"""AST passes about lifetimes that run before emission.

`box_escaped_locals`: the origin-erasure pattern of the manual's lifecycle pages,

    def recorder(mut events: List[String]) -> Pointer[List[String], MutUntrackedOrigin]:
        return Pointer(to=events).unsafe_origin_cast[MutUntrackedOrigin]()

    var events = List[String]()
    var log = recorder(events)      # an untracked pointer to the caller's local

The local's address escapes with its origin erased, so later writes through the pointer are invisible to the
origin checker. Such a local is moved into the untracked heap (a one-cell block, `m2v_box`): every use of the
name becomes `box[]`, and a call of an escaping function (or the `Pointer(to=x).unsafe_origin_cast[...]()`
expression itself) becomes the box pointer. Untracked memory never verifies (its operations require
`m2v_untracked()`), so this only makes the run match Mojo.
"""
from __future__ import annotations

from dataclasses import replace
from typing import Optional

from . import ast as A


def _erased_pointer_to(e: A.Expr) -> Optional[str]:
    """`Pointer(to=x).unsafe_origin_cast[...UntrackedOrigin]()`: x; else None."""
    if not (isinstance(e, A.Call) and isinstance(e.func, A.Attribute) and e.func.attr == "unsafe_origin_cast"
            and not e.args and not e.kwargs and len(e.params) == 1 and isinstance(e.params[0], A.Name)
            and e.params[0].id.endswith("UntrackedOrigin")):
        return None
    inner = e.func.value
    if isinstance(inner, A.Call) and isinstance(inner.func, A.Name) and inner.func.id == "Pointer" \
            and not inner.args and not inner.params and len(inner.kwargs) == 1 and inner.kwargs[0][0] == "to" \
            and isinstance(inner.kwargs[0][1], A.Name):
        return inner.kwargs[0][1].id
    return None


def _escape_index(d: A.FuncDef) -> Optional[int]:
    """A function whose whole body returns an origin-erased pointer to its `mut` parameter: that parameter's
    index; else None."""
    if d.metaparams or d.raises or len(d.body) != 1 or not isinstance(d.body[0], A.Return) \
            or d.body[0].value is None or d.self_convention is not None:
        return None
    x = _erased_pointer_to(d.body[0].value)
    for k, p in enumerate(d.params):
        if p.name == x and p.convention == "mut" and p.kind in ("normal", "posonly") and p.default is None:
            return k
    return None


def _names_declared(body: list[A.Stmt]) -> dict[str, int]:
    out: dict[str, int] = {}

    def fs(s: A.Stmt) -> None:
        if isinstance(s, A.VarDecl):
            out[s.name] = out.get(s.name, 0) + 1
        return None

    A.transform(body, lambda e: None, fs)
    return out


def box_escaped_locals(m: A.Module) -> bool:
    """Rewrites `m` in place; True when some local was boxed."""
    escapes = {d.name: k for d in m.decls if isinstance(d, A.FuncDef)
               for k in [_escape_index(d)] if k is not None}
    changed = False

    def fix(d: A.FuncDef) -> None:
        nonlocal changed
        declared = _names_declared(d.body)
        boxed: set[str] = set()

        def find(e: A.Expr) -> None:
            x = _erased_pointer_to(e)
            if x is None and isinstance(e, A.Call) and isinstance(e.func, A.Name) and e.func.id in escapes \
                    and not e.kwargs and len(e.args) > escapes[e.func.id] \
                    and isinstance(e.args[escapes[e.func.id]], A.Name):
                x = e.args[escapes[e.func.id]].id  # type: ignore[union-attr]
            if x is not None and declared.get(x) == 1:
                boxed.add(x)
            return None

        A.transform(d.body, find)
        if not boxed:
            return
        changed = True

        def box_name(x: str) -> str:
            return f"m2v_box_{x}"

        def fe(e: A.Expr) -> Optional[A.Expr]:
            x = _erased_pointer_to(e)
            if x is None and isinstance(e, A.Call) and isinstance(e.func, A.Name) and e.func.id in escapes \
                    and not e.kwargs and len(e.args) > escapes[e.func.id]:
                a = e.args[escapes[e.func.id]]
                if isinstance(a, A.Subscript) and not a.index and isinstance(a.value, A.Name) \
                        and a.value.id.startswith("m2v_box_") and a.value.id[8:] in boxed:
                    return A.Name(e.span, a.value.id)  # the escaping call: the box pointer itself
            if isinstance(e, A.Subscript) and not e.index and isinstance(e.value, A.Name) \
                    and e.value.id.startswith("m2v_box_") and e.value.id[8:] in boxed:
                return None
            if isinstance(e, A.Name) and e.id in boxed:
                return A.Subscript(e.span, A.Name(e.span, box_name(e.id)), [])
            if isinstance(e, A.Call) and isinstance(e.func, A.Attribute) and e.func.attr == "unsafe_origin_cast" \
                    and isinstance(e.func.value, A.Call) and isinstance(e.func.value.func, A.Name) \
                    and e.func.value.func.id == "Pointer" and len(e.func.value.kwargs) == 1:
                t = e.func.value.kwargs[0][1]
                if isinstance(t, A.Subscript) and not t.index and isinstance(t.value, A.Name) \
                        and t.value.id[8:] in boxed:
                    return A.Name(e.span, t.value.id)
            return None

        def fs(s: A.Stmt) -> Optional[A.Stmt]:
            if isinstance(s, A.VarDecl) and s.name in boxed and not s.is_ref:
                if s.value is None:
                    return None  # left as it is: the translator rejects the uses of a boxed name it cannot see
                params = [s.type] if s.type is not None else []
                return A.VarDecl(s.span, box_name(s.name), None,
                                 A.Call(s.span, A.Name(s.span, "m2v_box"), [s.value], [], params))  # type: ignore[arg-type]
            return None

        d.body = A.transform(d.body, fe, fs)

    def walk(d: object) -> None:
        if isinstance(d, A.FuncDef):
            fix(d)
        elif isinstance(d, A.StructDef):
            for md in d.methods:
                fix(md)

    for d in m.decls:
        walk(d)
    if changed:
        m.decls = [d for d in m.decls if not (isinstance(d, A.FuncDef) and d.name in escapes)]
    return changed


# ---------------------------------------------------------------- owned allocations in struct fields

def _span_of_field(e: A.Expr, fields: set) -> Optional[A.Expr]:
    """`P.unsafe_span()` with P = `base.f` for an `Allocation` field f: P; else None. (The rewrite runs bottom-up,
    so an inner span may already be the value form `m2v_cells_show(P)`.)"""
    if isinstance(e, A.Call) and isinstance(e.func, A.Name) and e.func.id == "m2v_cells_show" and len(e.args) == 1:
        return e.args[0]
    if isinstance(e, A.Call) and isinstance(e.func, A.Attribute) and e.func.attr == "unsafe_span" and not e.args \
            and not e.kwargs and isinstance(e.func.value, A.Attribute) and e.func.value.attr in fields \
            and _pure(e.func.value):
        return e.func.value
    return None


def _pure(e: A.Expr) -> bool:
    if isinstance(e, A.Call) and isinstance(e.func, A.Name) and e.func.id == "old" and len(e.args) == 1:
        return _pure(e.args[0])  # `old(self).f` in a postcondition
    return isinstance(e, (A.Name, A.IntLit)) or (isinstance(e, A.Attribute) and _pure(e.value))


def owned_allocations(m: A.Module) -> set[str]:
    """`Allocation[T]` fields (integer T) that a struct owns and uses only through `unsafe_span()` element reads and
    writes, `fill`, `len`, printing, `dealloc(self.f^)` and the initializing `self.f = alloc(...)`: their type
    becomes `M2vCells[T]`, a verified owned region (the struct is the only way to reach the memory, so Rust
    ownership is the provenance), and their uses become `m2v_cells_*` operations. A field used any other way (a
    pointer taken from it, passed elsewhere) keeps the untracked model. Returns the field names rewritten."""
    cand: dict[str, list] = {}
    for d in m.decls:
        if isinstance(d, A.StructDef):
            for f in d.fields:
                t = f.type
                if t is not None and t.name == "Allocation" and len(t.args) == 1 and not t.args[0].args \
                        and t.args[0].name in ("Int", "UInt", "Int8", "Int16", "Int32", "Int64", "UInt8", "UInt16",
                                               "UInt32", "UInt64", "Byte"):
                    cand.setdefault(f.name, []).append((d, f))
    # a field name is rewritten when every struct field of that name is such an Allocation (uses are matched by
    # name, so another struct's field of the same name and another type must not be touched)
    other = {f.name for d in m.decls if isinstance(d, A.StructDef) for f in d.fields
             if not any(f is g for _, g in cand.get(f.name, []))}
    names = {n for n in cand if n not in other}
    if not names:
        return set()

    def rewrite(body: list) -> list:
        def fe(e: A.Expr) -> Optional[A.Expr]:
            if isinstance(e, A.Call) and isinstance(e.func, A.Attribute) and e.func.attr == "fill" \
                    and len(e.args) == 1 and not e.kwargs:
                p = _span_of_field(e.func.value, names)
                if p is not None:
                    return A.Call(e.span, A.Name(e.span, "m2v_cells_fill"), [p, e.args[0]])
            if isinstance(e, A.Subscript) and len(e.index) == 1 and e.kw is None:
                p = _span_of_field(e.value, names)
                if p is not None:
                    return A.Call(e.span, A.Name(e.span, "m2v_cells_get"), [p, e.index[0]])
            if isinstance(e, A.Call) and isinstance(e.func, A.Name) and e.func.id == "len" and len(e.args) == 1:
                p = _span_of_field(e.args[0], names)
                if p is None and isinstance(e.args[0], A.Attribute) and e.args[0].attr in names:
                    p = e.args[0]
                if p is not None:
                    return A.Call(e.span, A.Name(e.span, "m2v_cells_len"), [p])
            if isinstance(e, A.Call) and isinstance(e.func, A.Name) and e.func.id == "dealloc" and len(e.args) == 1 \
                    and isinstance(e.args[0], A.Transfer) and isinstance(e.args[0].value, A.Attribute) \
                    and e.args[0].value.attr in names:
                return A.Call(e.span, A.Name(e.span, "m2v_cells_free"), [e.args[0]])
            p = _span_of_field(e, names)
            if p is not None:
                return A.Call(e.span, A.Name(e.span, "m2v_cells_show"), [p])  # written (`String(..., span)`)
            return None

        def fs(s: A.Stmt) -> Optional[A.Stmt]:
            if isinstance(s, (A.Assign, A.AugAssign)) and isinstance(s.target, A.Call) \
                    and isinstance(s.target.func, A.Name) and s.target.func.id == "m2v_cells_get":
                p, i = s.target.args
                if not _pure(i):
                    return None  # left as a call target: the translator rejects it
                v = s.value if isinstance(s, A.Assign) else A.BinOp(s.span, s.op, s.target, s.value)
                return A.ExprStmt(s.span, A.Call(s.span, A.Name(s.span, "m2v_cells_set"), [p, i, v]))
            return None

        return A.transform(body, fe, fs)

    new_bodies: dict[int, list] = {}
    for d in m.decls:
        for fd in ([d] if isinstance(d, A.FuncDef) else d.methods if isinstance(d, A.StructDef) else []):
            new_bodies[id(fd)] = rewrite(fd.body)
    # every remaining use of such a field must be an initializing assignment or one of the operations
    bad: set[str] = set()

    def check(x: object, parent_ok: bool = False) -> None:
        if isinstance(x, A.Assign) and isinstance(x.target, A.Attribute) and x.target.attr in names \
                and isinstance(x.value, A.Call) and isinstance(x.value.func, A.Name) and x.value.func.id == "alloc":
            check(x.value)
            return
        if isinstance(x, A.Call) and isinstance(x.func, A.Name) and x.func.id.startswith("m2v_cells_"):
            for k, a in enumerate(x.args):
                if k == 0:
                    if isinstance(a, A.Transfer):
                        a = a.value
                    check(a.value if isinstance(a, A.Attribute) else a)
                else:
                    check(a)
            return
        if isinstance(x, A.Attribute) and x.attr in names:
            bad.add(x.attr)
        if isinstance(x, (list, tuple)):
            for y in x:
                check(y)
        elif hasattr(x, "__dataclass_fields__") and not isinstance(x, A.TypeRef):
            for f in x.__dataclass_fields__:
                check(getattr(x, f))

    for body in new_bodies.values():
        check(body)
    ok = names - bad
    if not ok:
        return set()
    names = ok
    for d in m.decls:
        for fd in ([d] if isinstance(d, A.FuncDef) else d.methods if isinstance(d, A.StructDef) else []):
            fd.body = rewrite(fd.body)
        if isinstance(d, A.StructDef):
            for f in d.fields:
                if f.name in names and f.type is not None and f.type.name == "Allocation":
                    f.type = replace(f.type, name="M2vCells")
    return names
