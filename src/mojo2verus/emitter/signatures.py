"""Emitter mixin: Pass 1: signatures, `ref` returns, ArcPointer, imports, and opaque stdlib items."""

from __future__ import annotations

import copy
import re
from dataclasses import replace
from typing import Optional

from .. import ast as A
from ..build import Unsupported, build_module
from ..parse import Span
from ..types import BOOL, INT, INT_TYPES, SPECINT, STRING, RType, seq_of
from .. import stdlib_names
from .common import (BUILTIN_NAMES, Binding, Ctx, FnRef, FnSig, StructInfo, TokenInfo, TranslateError, Var, err,
                     rename_free, rname, translator_names)


class SignaturesMixin:
    # ------------------------------------------------------------- pass 1: signatures

    # ---- `-> ref[origin] T` functions: a key function computing the index of the place the result names

    @staticmethod
    def _path_key(e: A.Expr) -> Optional[str]:
        if isinstance(e, A.Name):
            return e.id
        if isinstance(e, A.Attribute):
            b = SignaturesMixin._path_key(e.value)
            return None if b is None else f"{b}.{e.attr}"
        return None

    def ref_template(self, d: A.FuncDef) -> tuple[A.Expr, bool]:
        """The place every `return` of a ref-returning function names: `Base[idx]` (True) or `Base` (False), with
        Base a path rooted at a parameter or `self`; all returns must share it."""
        rets: list[A.Expr] = []

        def walk(st):
            if isinstance(st, A.Return):
                if st.value is None:
                    raise err(st.span, "a `ref` function returning nothing")
                rets.append(st.value)
            for fl in getattr(st, "__dataclass_fields__", {}):
                v = getattr(st, fl)
                for x in (v if isinstance(v, list) else [v]):
                    if isinstance(x, A.Stmt):
                        walk(x)
                    elif isinstance(x, tuple):
                        for y in x:
                            if isinstance(y, list):
                                for z in y:
                                    if isinstance(z, A.Stmt):
                                        walk(z)
                            elif isinstance(y, A.Stmt):
                                walk(y)
        for st in d.body:
            walk(st)
        if not rets:
            raise err(d.span, "a `ref` function without a `return`")
        roots = {p.name for p in d.params} | ({"self"} if d.self_convention is not None else set())
        shapes = set()
        def strip(x: A.Expr) -> A.Expr:
            # `self._data.unsafe_ptr().unsafe_origin_cast[...]()`: the untracked pointer `self._data` itself
            while isinstance(x, A.Call) and isinstance(x.func, A.Attribute) and not x.args and not x.kwargs \
                    and x.func.attr in ("unsafe_ptr", "unsafe_origin_cast"):
                x = x.func.value
            return x
        if any(isinstance(r, A.Subscript) and r.kw == "unsafe_offset" for r in rets):
            self.raw_ref_fns.add(id(d))  # (through untracked memory: no length to bound the index by)
        rets = [replace(r, value=strip(r.value), kw=None) if isinstance(r, A.Subscript) and r.kw == "unsafe_offset"
                and len(r.index) == 1 else r for r in rets]
        union = self.ref_union(rets, roots)
        if union is not None:
            return union, "union"  # type: ignore[return-value]
        for r in rets:
            sub = isinstance(r, A.Subscript) and len(r.index) == 1 and not isinstance(r.index[0], (A.Slice, A.KwArg))
            base = r.value if sub else r
            k = self._path_key(base)
            if k is None or k.split(".")[0] not in roots:
                raise err(r.span, "a `ref` result must name a place rooted at an argument (`xs[i]`, `self.names[i]`)")
            shapes.add((k, sub))
        if len(shapes) != 1:
            raise err(d.span, "a `ref` function whose returns name different places")
        r0 = rets[0]
        sub = isinstance(r0, A.Subscript) and len(r0.index) == 1
        return (r0.value if sub else r0), sub

    @staticmethod
    def _ref_leaves(e: A.Expr) -> list[A.Expr]:
        if isinstance(e, A.IfExp):
            return SignaturesMixin._ref_leaves(e.body) + SignaturesMixin._ref_leaves(e.orelse)
        return [e]

    def ref_union(self, rets: list[A.Expr], roots: set[str]) -> Optional[A.Expr]:
        """`-> ref[a, b] T` returning one of several whole places (`return a if cond else b`): the places, as an
        `A.TupleLit` in a fixed order, or None when the returns are not of that form. The key function returns the
        index of the chosen place, and a call denotes the conditional read of the places (not a place: writing
        through it is rejected)."""
        leaves = [x for r in rets for x in self._ref_leaves(r)]
        keys = [self._path_key(x) for x in leaves]
        if any(k is None or k.split(".")[0] not in roots for k in keys) or len(set(keys)) < 2:
            return None
        order = list(dict.fromkeys(keys))
        first = {k: x for k, x in zip(keys, leaves)}
        return A.TupleLit(leaves[0].span, [first[k] for k in order])

    def ref_key_fn(self, d: A.FuncDef) -> A.FuncDef:
        """The key function of a ref-returning `d`: the same arguments and errors, returning the index."""
        template, sub = self.ref_template(d)

        def choice(x: A.Expr) -> A.Expr:
            if isinstance(x, A.IfExp):
                return replace(x, body=choice(x.body), orelse=choice(x.orelse))
            assert isinstance(template, A.TupleLit)
            return A.IntLit(x.span, [self._path_key(t) for t in template.elts].index(self._path_key(x)))

        def ret(st):
            if isinstance(st, A.Return) and st.value is not None:
                if sub == "union":
                    return A.Return(st.span, choice(st.value))
                return A.Return(st.span, st.value.index[0] if sub else A.IntLit(st.span, 0))
            return None
        body = A.transform(d.body, lambda e: None, ret)
        params = [replace(p, convention="read") if p.convention == "ref" else p for p in d.params]
        sc = "read" if d.self_convention == "ref" else d.self_convention
        specs = A.FuncSpecs(requires=list(d.specs.requires))
        if sub == "union":
            sp = d.span
            n = len(template.elts)  # type: ignore[union-attr]
            specs.ensures.append(A.Compare(sp, A.IntLit(sp, 0), ["<=", "<"], [A.Name(sp, "result"), A.IntLit(sp, n)]))
        elif sub and id(d) not in self.raw_ref_fns:
            # Mojo bounds-checks `Base[idx]` in the body (it aborts out of range): the key proves it is in range,
            # and callers may rely on it
            sp = d.span
            specs.ensures.append(A.Compare(sp, A.IntLit(sp, 0), ["<=", "<"],
                                           [A.Name(sp, "result"), A.Call(sp, A.Name(sp, "len"), [template])]))
        return replace(d, name=f"{d.name}__m2v_key", params=params, ret=A.TypeRef("Int", [], d.span), body=body,
                       self_convention=sc, ret_ref=False, specs=specs)

    def ref_place(self, owner: Optional[str], fname: str, recv: Optional[A.Expr], args: list[A.Expr],
                  kwargs: list[tuple[str, A.Expr]], params: list[A.Expr], ctx: Ctx, sp: Span) -> A.Expr:
        """Evaluate the key of a ref call (arguments, errors) and return the place it denotes."""
        d, template, sub = self.ref_fns[(owner, fname)]
        if sub == "union":
            return self.ref_union_place(d, template, fname, recv, args, kwargs, params, ctx, sp)
        root0 = self._path_key(template).split(".")[0]  # type: ignore[union-attr]
        if recv is not None and root0 == "self" and not self._is_place(recv) and not ctx.in_spec:
            # `IndexSome(42)[0]`: the place is in a temporary; evaluate it once into a variable
            recv = self.hoist_operands([recv], ctx, sp)[0]
        callee: A.Expr = A.Name(sp, f"{fname}__m2v_key") if recv is None else A.Attribute(sp, recv, f"{fname}__m2v_key")
        code, t = self.expr(A.Call(sp, callee, list(args), list(kwargs), list(params)), ctx)
        k = ctx.fresh("rk")
        ctx.pre.append((f"let {k}: i64 = {code};", sp))
        ctx.declare(k, Var(k, INT, "local", mutable=False))
        mapping: dict[str, A.Expr] = {}
        for p_, a in zip(d.params, args):
            mapping[p_.name] = a
        for kname, a in kwargs:
            mapping[kname] = a
        if recv is not None:
            mapping["self"] = recv
        root = self._path_key(template).split(".")[0]  # type: ignore[union-attr]
        if root in mapping and not self._is_place(mapping[root]):
            raise err(sp, f"the `ref` result of `{fname}` names a place in a value that is not a variable")
        base = A.subst_names(template, mapping)
        assert base is not None
        return A.Subscript(sp, base, [A.Name(sp, k)]) if sub else base

    def ref_union_place(self, d: A.FuncDef, template: A.Expr, fname: str, recv: Optional[A.Expr],
                        args: list[A.Expr], kwargs: list[tuple[str, A.Expr]], params: list[A.Expr], ctx: Ctx,
                        sp: Span) -> A.Expr:
        """A call of a `ref[a, b]` function: its key (which place) evaluated now, then the read of that place."""
        assert isinstance(template, A.TupleLit)
        if recv is not None and not self._is_place(recv) and not ctx.in_spec:
            recv = self.hoist_operands([recv], ctx, sp)[0]
        callee: A.Expr = A.Name(sp, f"{fname}__m2v_key") if recv is None else A.Attribute(sp, recv, f"{fname}__m2v_key")
        code, _ = self.expr(A.Call(sp, callee, list(args), list(kwargs), list(params)), ctx)
        k = ctx.fresh("rk")
        ctx.pre.append((f"let {k}: i64 = {code};", sp))
        ctx.declare(k, Var(k, INT, "local", mutable=False))
        mapping: dict[str, A.Expr] = {p_.name: a for p_, a in zip(d.params, args)}
        mapping.update(dict(kwargs))
        if recv is not None:
            mapping["self"] = recv
        places = []
        for t in template.elts:
            root = self._path_key(t).split(".")[0]  # type: ignore[union-attr]
            if root in mapping and not self._is_place(mapping[root]):
                raise err(sp, f"the `ref` result of `{fname}` names a place in a value that is not a variable")
            places.append(A.subst_names(t, mapping))
        if ctx.in_spec:
            out = places[-1]
            for i in range(len(places) - 2, -1, -1):
                out = A.IfExp(sp, A.Compare(sp, A.Name(sp, k), ["=="], [A.IntLit(sp, i)]), places[i], out)
            return out
        # a read-only local: a copy of the chosen place (Copy types) or a shared reference to it (a conditional
        # over the places themselves would move them)
        codes = [self.expr(pl, ctx) for pl in places]
        t = codes[0][1]
        if any(ct != t for _, ct in codes):
            raise err(sp, f"the places `{fname}` may return have different types")
        copy = self.is_copy_type(t)
        arm = (lambda c: c) if copy else (lambda c: c if c.startswith("&") else f"&{c}")
        sel = arm(codes[-1][0])
        for i in range(len(codes) - 2, -1, -1):
            sel = f"if {k} == {i}i64 {{ {arm(codes[i][0])} }} else {{ {sel} }}"
        name = ctx.fresh("ru")
        ctx.pre.append((f"let {name}: {'' if copy else '&'}{t.rust()} = {sel};", sp))
        ctx.declare(name, Var(name, t, "loopvar" if copy else "read", mutable=False))
        return A.Name(sp, name)

    def layout(self, t: RType, sp: Span) -> tuple[int, int]:
        """(size, alignment) of a type, as `std.sys.size_of` / `align_of` report it (C layout; probed on Mojo
        1.2.0: fields in order with padding, `@align(n)` raises but never lowers the alignment, an empty struct is
        (0, 1), a SIMD vector is aligned to its size, String and List are (24, 8))."""
        rnd = lambda x, a: (x + a - 1) // a * a  # noqa: E731
        if t.is_int:
            b = t.int_info.bits // 8
            return b, b
        if t == BOOL:
            return 1, 1
        if t.kind == "float":
            b = 8 if t.rust() == "f64" else 4
            return b, b
        if t.kind == "simd":
            es, _ = self.layout(t.args[0], sp)
            n = es * int(t.name)
            return n, n
        if t.kind == "array":
            es, ea = self.layout(t.args[0], sp)
            return es * int(t.name), ea
        if t.kind in ("string", "list"):
            return 24, 8
        if t.kind == "optional":
            ps, pa = self.layout(t.args[0], sp)
            return rnd(ps + 1, pa), pa
        if t.kind == "struct" and t.name in self.structs and "m2v_opaque" not in self.structs[t.name].decl.decorators:
            info = self.structs[t.name]
            off, al = 0, 1
            for _, ft in info.fields:
                fs, fa = self.layout(ft, sp)
                off = rnd(off, fa) + fs
                al = max(al, fa)
            for d in info.decl.decorators:
                if d.startswith("align="):
                    al = max(al, int(d[6:]))
            return rnd(off, al), al
        raise err(sp, f"size_of/align_of of {t} is not modeled")

    # ---- ArcPointer: a shared cell (Rc<RefCell<T>> at run time), opaque to proofs

    def arc_new(self, e: A.Call, ctx: Ctx) -> tuple[str, RType]:
        if ctx.in_spec:
            raise err(e.span, "ArcPointer in a specification")
        pt = self.resolve_type(self.type_from_expr(e.params[0])) if e.params else None
        code, at = self.expr(e.args[0], ctx, want=pt, consume=True)
        if pt is not None and at != pt:
            raise err(e.span, f"ArcPointer[{pt}]({at})")
        return f"{self.arc_helper('new', at)}({code})", RType("arc", "", (at,))

    def arc_helper(self, op: str, et: RType) -> str:
        """Typed cell operations. A cell receives values only through `new` and `set`, which require the value's
        well-formedness (`wf`), so `take` and the copying read may ensure it (trusted, external)."""
        key = re.sub(r"[^A-Za-z0-9_]", "_", et.rust())
        name = f"m2v_arc_{op}_{key}"
        if name in self.simd_fns:
            return name
        t, wf = et.rust(), self.has_wf(et)
        if op == "new":
            code = (f"fn {name}(v: {t}) -> (r: MArc<{t}>)\n" + ("    requires v.wf(),\n" if wf else "")
                    + "{\n    MArc::new(v)\n}\n")
        elif op == "set":
            code = (f"fn {name}(a: &MArc<{t}>, v: {t})\n" + ("    requires v.wf(),\n" if wf else "")
                    + "{\n    a.set(v)\n}\n")
        elif op == "take":
            code = (f"#[verifier::external_body]\nfn {name}(a: &MArc<{t}>) -> (r: {t})\n"
                    + ("    ensures r.wf(),\n" if wf else "") + "{\n    a.inner.borrow_mut().take().unwrap()\n}\n")
        else:
            code = (f"#[verifier::external_body]\nfn {name}(a: &MArc<{t}>) -> (r: {t})\n"
                    + ("    ensures r.wf(),\n" if wf else "") + "{\n    let g = a.inner.borrow();\n"
                    f"    let v = g.as_ref().unwrap();\n    {self.copy_expr(et, '(*v)')}\n}}\n")
        self.simd_fns[name] = code
        return name

    def arc_get(self, p: A.Expr, pt: RType, ctx: Ctx) -> tuple[str, RType]:
        """`p[]` read: a copy of the shared value. Proofs know nothing about it (the helper has no
        postcondition), so a write through any other copy of the pointer cannot contradict a proof."""
        if ctx.in_spec:
            raise err(p.span, "ArcPointer's value in a specification")
        et = pt.args[0]
        if not (self.is_copy_type(et) or et.kind in ("list", "string", "struct", "variant")) or (
                et.kind in ("struct", "variant") and not self._copyable_field(et)):
            raise err(p.span, f"reading an ArcPointer to {et} (only a method call or a write on `p[]` is modeled)")
        name = self.arc_helper("get", et)
        code, _ = self.expr(p, ctx)
        return f"{name}(&{code})", et

    def arc_method(self, f: A.Attribute, pt: RType, e: A.Call, ctx: Ctx) -> tuple[str, RType]:
        """`p[].m(args)` in an expression: take the value, call the method on it, put it back."""
        sp = e.span
        if ctx.no_hoist:
            raise err(sp, "a method call through an ArcPointer inside a condition (bind its result first)")
        if not all(self.arc_safe(x, ctx) for x in [*e.args, *[v for _, v in e.kwargs]]):
            raise err(sp, "a method call through an ArcPointer whose arguments are not plain values")
        root = f.value
        if not (isinstance(root.value, A.Name) or (isinstance(root.value, A.Attribute)
                                                    and isinstance(root.value.value, A.Name))):
            raise err(sp, "a method call through an ArcPointer that is not a variable or a field")
        pcode, _ = self.expr(root.value, ctx)
        tmp, res = ctx.fresh("arcv"), ctx.fresh("arcr")
        et = pt.args[0]
        ctx.pre.append((f"let mut {tmp}: {et.rust()} = {self.arc_helper('take', et)}(&{pcode});", sp))
        ctx.declare(tmp, Var(tmp, et, "local"))
        code, rt = self.expr(replace(e, func=replace(f, value=A.Name(root.span, tmp))), ctx)
        ctx.pre.append((f"let {res}: {rt.rust()} = {code};", sp))
        ctx.pre.append((f"{self.arc_helper('set', et)}(&{pcode}, {tmp});", sp))
        return res, rt

    ARC_SAFE = (A.Name, A.IntLit, A.StrLit, A.BoolLit, A.FloatLit)

    def arc_safe(self, e: A.Expr, ctx: Ctx) -> bool:
        """Evaluating `e` cannot read or write any ArcPointer's value, call anything, or raise."""
        if isinstance(e, self.ARC_SAFE):
            return True
        if isinstance(e, A.Transfer):
            return isinstance(e.value, A.Name)
        if isinstance(e, A.Attribute):
            return self.arc_safe(e.value, ctx)
        if isinstance(e, A.UnaryOp):
            return self.arc_safe(e.operand, ctx)
        if isinstance(e, A.BinOp):
            return e.op in ("+", "-", "*", "&", "|", "^") and self.arc_safe(e.left, ctx) and self.arc_safe(e.right, ctx)
        return False

    def arc_root(self, e: A.Expr, ctx: Ctx) -> Optional[tuple[A.Subscript, list[A.Expr]]]:
        """The `p[]` (of an ArcPointer p) a place starts from, with the index expressions along the way."""
        idx: list[A.Expr] = []
        while True:
            if isinstance(e, A.Subscript) and not e.index and e.kw is None:
                pt = self.peek_type(e.value, ctx)
                if pt is not None and pt.kind == "arc":
                    return e, idx
                return None
            if isinstance(e, A.Subscript) and e.kw is None:
                idx.extend(e.index)
                e = e.value
            elif isinstance(e, A.Attribute):
                e = e.value
            else:
                return None

    ARC_MUT_METHODS = {"append", "insert", "clear", "extend", "add", "reverse", "pop", "discard", "remove"}

    def arc_stmt(self, s: A.Stmt, ctx: Ctx) -> bool:
        """A write through `p[]`: read the value, update the copy, write it back. The rest of the statement
        must not touch any ArcPointer's value (or call or raise), so no write can come in between."""
        if isinstance(s, (A.Assign, A.AugAssign)):
            target, rest = s.target, [s.value]
        elif isinstance(s, A.ExprStmt) and isinstance(s.value, A.Call) and isinstance(s.value.func, A.Attribute):
            target, rest = s.value.func.value, [*s.value.args, *[v for _, v in s.value.kwargs]]
        else:
            return False
        r = self.arc_root(target, ctx)
        if r is None:
            return False
        root, idx = r
        sp = s.span
        if isinstance(s, A.ExprStmt) and s.value.func.attr not in self.ARC_MUT_METHODS:
            raise err(sp, f"`.{s.value.func.attr}()` through an ArcPointer (call it on a copy: `var v = p[]`)")
        if not all(self.arc_safe(x, ctx) for x in [*rest, *idx]):
            raise err(sp, "a write through an ArcPointer whose other operands are not plain values")
        pt = self.peek_type(root.value, ctx)
        if not (isinstance(root.value, A.Name) or (isinstance(root.value, A.Attribute)
                                                    and isinstance(root.value.value, A.Name))):
            raise err(sp, "a write through an ArcPointer that is not a variable or a field")
        pcode, _ = self.expr(root.value, ctx)
        if isinstance(s, A.Assign) and s.target is root:
            code, vt = self.expr(s.value, ctx, want=pt.args[0], consume=True)
            if vt != pt.args[0]:
                raise err(sp, f"storing {vt} through an ArcPointer to {pt.args[0]}")
            self.line(f"{self.arc_helper('set', pt.args[0])}(&{pcode}, {code});", sp)
            return True
        tmp = ctx.fresh("arcv")
        et = pt.args[0]
        self.line(f"let mut {tmp}: {et.rust()} = {self.arc_helper('take', et)}(&{pcode});", sp)
        ctx.declare(tmp, Var(tmp, et, "local"))
        def swap(x: A.Expr) -> A.Expr:
            if x is root:
                return A.Name(root.span, tmp)
            if isinstance(x, A.Subscript):
                return replace(x, value=swap(x.value))
            if isinstance(x, A.Attribute):
                return replace(x, value=swap(x.value))
            return x
        if isinstance(s, A.ExprStmt):
            s2 = replace(s, value=replace(s.value, func=replace(s.value.func, value=swap(s.value.func.value))))
        else:
            s2 = replace(s, target=swap(s.target))
        self.stmt(s2, ctx)
        self.line(f"{self.arc_helper('set', et)}(&{pcode}, {tmp});", sp)
        return True

    @staticmethod
    def closure_updates_captures(fr: "FnRef") -> bool:
        """Whether the closure's body may change a captured value (an assignment to it, or any method call on it):
        then copies of the closure would each keep their own state, and one alias for all copies would be wrong."""
        d = fr.sig.decl
        if d is None:
            return True
        explicit = {c for _, c in (d.captures or [])}
        local = {p.name for p in d.params}
        found = [False]

        def is_cap(n: Optional[str]) -> bool:
            # explicit captures, or (implicit capturing) any name that is not the closure's own
            return n is not None and (n in explicit or (d.captures is None and n not in local))

        def root(x: object) -> Optional[str]:
            while isinstance(x, (A.Attribute, A.Subscript)):
                x = x.value
            return x.id if isinstance(x, A.Name) else None

        def visit(x: object) -> None:
            if found[0] or x is None:
                return
            if isinstance(x, A.VarDecl):
                local.add(x.name)
            if isinstance(x, (A.Assign, A.AugAssign)) and is_cap(root(x.target)):
                found[0] = True
            if isinstance(x, A.Call) and isinstance(x.func, A.Attribute) and is_cap(root(x.func.value)):
                found[0] = True
            if isinstance(x, list):
                for y in x:
                    visit(y)
            elif hasattr(x, "__dataclass_fields__"):
                for k in x.__dataclass_fields__:
                    visit(getattr(x, k))

        visit(d.body)
        return found[0]

    @staticmethod
    def float_literal_for(e: A.Expr, t: Optional[RType]) -> A.Expr:
        """An integer literal (`22`, `-3`) where a float is expected: the float literal of the same value."""
        if t is None or t.kind != "float":
            return e
        if isinstance(e, A.IntLit):
            return A.FloatLit(e.span, str(e.value))
        if isinstance(e, A.UnaryOp) and e.op == "-" and isinstance(e.operand, A.IntLit):
            return A.FloatLit(e.span, str(-e.operand.value))
        return e

    def owned_deref(self, e: A.Expr, ctx: Ctx) -> bool:
        """`e[]` where `e` is an OwnedPointer (represented by the value it owns): only OwnedPointer is imported
        among the pointer-like types whose empty subscript reaches here (raw pointers and `Pointer` aliases are
        handled before), and Mojo has type-checked the subscript."""
        if not self.owned_imported:
            return False
        t = self.peek_type(e, ctx)
        return t is not None and t.kind not in ("ptr", "region", "arc")

    def ptr_alias_place(self, e: A.Expr, ctx: Ctx) -> Optional[A.Expr]:
        """The place a safe `Pointer(to=place)` (or a variable holding one) points to, or None."""
        if isinstance(e, A.Name):
            v = ctx.lookup(e.id)
            return getattr(v, "place") if v is not None and v.conv == "ptralias" else None
        if isinstance(e, A.Call) and isinstance(e.func, A.Name) and e.func.id == "Pointer" and not e.args \
                and [k for k, _ in e.kwargs] == ["to"] and ctx.lookup("Pointer") is None and "Pointer" not in self.fns:
            place = e.kwargs[0][1]
            if not self._is_place(place):
                raise err(e.span, "Pointer(to=...) of a value that is not a variable, field or element")
            for i in self._place_indices(place):
                if isinstance(i, A.Name) and (ctx.lookup(i.id) is None or ctx.lookup(i.id).mutable):
                    raise err(e.span, "Pointer(to=xs[i]) needs an immutable index")
            root = place
            while isinstance(root, (A.Attribute, A.Subscript)):
                root = root.value
            rv = ctx.lookup(root.id) if isinstance(root, A.Name) else None
            if rv is None or rv.conv not in ("local", "mut", "var", "read", "loopvar"):
                raise err(e.span, "Pointer(to=...) of this place")
            return place
        if isinstance(e, A.Call) and isinstance(e.func, A.Attribute) and self.ptr_ref_fns:
            pt = self.peek_type(e.func.value, ctx)
            if pt is not None and pt.kind == "struct" and pt.name in self.structs \
                    and (self.structs[pt.name].decl.name, e.func.attr) in self.ptr_ref_fns:
                if not self._is_place(e.func.value):
                    raise err(e.span, "a Pointer into a temporary value")
                return self.ref_call_of(e, ctx, ptr=True)
        return None

    def ref_call_of(self, e: A.Expr, ctx: Ctx, ptr: bool = False) -> Optional[A.Expr]:
        """The place a call of a ref-returning function denotes (its key evaluated now), or None."""
        if isinstance(e, A.Subscript) and e.kw is None and e.index \
                and not any(isinstance(i, (A.Slice, A.KwArg)) for i in e.index):
            pt = self.peek_type(e.value, ctx)
            if pt is not None and pt.kind == "struct" and pt.name in self.structs \
                    and (self.structs[pt.name].decl.name, "__getitem__") in self.ref_fns:
                e = A.Call(e.span, A.Attribute(e.span, e.value, "__getitem__"), list(e.index))
        if not isinstance(e, A.Call):
            return None
        f = e.func
        if isinstance(f, A.Name) and (None, f.id) in self.ref_fns and ctx.lookup(f.id) is None:
            return self.ref_place(None, f.id, None, e.args, e.kwargs, e.params, ctx, e.span)
        if isinstance(f, A.Attribute):
            pt = self.peek_type(f.value, ctx)
            if pt is not None and pt.kind == "struct" and pt.name in self.structs:
                owner = self.structs[pt.name].decl.name
                if (owner, f.attr) in self.ref_fns and ((owner, f.attr) not in self.ptr_ref_fns or ptr):
                    return self.ref_place(owner, f.attr, f.value, e.args, e.kwargs, e.params, ctx, e.span)
        return None

    def pointer_result_method(self, sd: A.StructDef, m: A.FuncDef) -> A.FuncDef:
        """`def as_ptr(mut self) -> Pointer[T, origin_of(P)]: return Pointer(to=P)` with P a path into `self`
        (through OwnedPointer fields, `self.o_ptr[]`): the method names the place P, as a `ref` method does. It
        becomes one (`ptr_ref_fns`); only `var p = x.as_ptr()` uses it (a Pointer alias of the place)."""
        body = [st for st in m.body if not isinstance(st, A.SpecStmt)]
        if m.ret is None or m.ret.name != "Pointer" or m.self_convention is None or len(body) != 1 \
                or not isinstance(body[0], A.Return):
            return m
        rv = body[0].value
        if not (isinstance(rv, A.Call) and isinstance(rv.func, A.Name) and rv.func.id == "Pointer" and not rv.args
                and [k for k, _ in rv.kwargs] == ["to"]):
            return m
        owned = {f.name for f in sd.fields if f.type is not None and f.type.name == "OwnedPointer"}

        def strip(x: A.Expr) -> Optional[A.Expr]:
            if isinstance(x, A.Subscript) and not x.index and x.kw is None:
                if isinstance(x.value, A.Attribute) and isinstance(x.value.value, A.Name) \
                        and x.value.value.id == "self" and x.value.attr in owned:
                    return x.value  # (an OwnedPointer is the value it owns)
                return None
            if isinstance(x, A.Attribute):
                b = strip(x.value)
                return None if b is None else replace(x, value=b)
            return x if isinstance(x, A.Name) else None
        place = strip(rv.kwargs[0][1])
        if place is None or self._path_key(place) is None or self._path_key(place).split(".")[0] != "self":
            return m
        ptr = m.ret.args[0] if m.ret.args and not isinstance(m.ret.args[0], A.KwArg) else None
        if not isinstance(ptr, A.TypeRef):
            return m
        self.ptr_ref_fns.add((sd.name, m.name))
        return replace(m, ret=ptr, ret_ref=True, body=[replace(body[0], value=place)])

    def rewrite_ref_fns(self) -> None:
        """Replace each ref-returning function (and method) by its key function; calls use `ref_place`."""
        decls = []
        self.m.decls = [replace(d, methods=[self.pointer_result_method(d, m) for m in d.methods])
                        if isinstance(d, A.StructDef) else d for d in self.m.decls]
        for d in self.m.decls:
            if isinstance(d, A.FuncDef) and d.ret_ref:
                tmpl, sub = self.ref_template(d)
                self.ref_fns[(None, d.name)] = (d, tmpl, sub)
                decls.append(self.ref_key_fn(d))
                continue
            if isinstance(d, A.StructDef) and any(m.ret_ref for m in d.methods):
                ms = []
                for m in d.methods:
                    if m.ret_ref:
                        tmpl, sub = self.ref_template(m)
                        self.ref_fns[(d.name, m.name)] = (m, tmpl, sub)
                        ms.append(self.ref_key_fn(m))
                    else:
                        ms.append(m)
                d = replace(d, methods=ms)
            decls.append(d)
        self.m = replace(self.m, decls=decls)

    def collect(self) -> None:
        self.rewrite_ref_fns()
        if not any(isinstance(d, A.StructDef) and d.name == "StopIteration" for d in self.m.decls):
            # Mojo's builtin `StopIteration` (std.iter): an empty, trivially copyable error struct
            sp = Span(self.m.file, 1, 0)
            sd = A.StructDef("StopIteration", [A.TypeRef("TrivialRegisterPassable", [], sp)], [], [],
                             ["fieldwise_init"], [], sp)
            self.structs["StopIteration"] = StructInfo("StopIteration", [], True, False, False, sd)
            self.builtin_structs = ["StopIteration"]
        self.m.decls = [d for d in self.m.decls if not self.restates_builtin(d)]
        for d in self.m.decls:
            name = getattr(d, "name", None)
            if isinstance(d, (A.FuncDef, A.StructDef, A.TraitDef, A.ComptimeDecl)) \
                    and (name in BUILTIN_NAMES or name in INT_TYPES):
                raise err(d.span, f"a module-level definition named `{name}` shadows the builtin the translator "
                                  "models (rename it)")
        for d in self.m.decls:
            if isinstance(d, A.TraitDef):
                self.traits[d.name] = d
        for d in self.m.decls:
            if isinstance(d, A.Import) and d.module == "m2v":
                self.check_import(d)  # m2v types may appear in token fields
        for d in self.m.decls:
            if isinstance(d, A.StructDef) and "ghost" in d.decorators:
                if d.metaparams:
                    raise err(d.span, "generic @ghost structs")
                self.tokens[d.name] = TokenInfo(d.name, d, linear="explicit_destroy" in d.decorators)
        for info in self.tokens.values():
            for f in info.decl.fields:
                ft = self.resolve_type(f.type)
                if ft.is_int:
                    ft = SPECINT  # a ghost integer is mathematical
                elif ft.kind == "list":
                    ft = seq_of(self.spec_type(ft.args[0]))  # a ghost sequence
                elif not (ft == BOOL or ft.kind in ("token", "pptr", "tmap")):
                    raise err(f.span, f"@ghost struct fields are integers, Bool, Lists, PPtrs, tokens or "
                                      f"TrackedMaps, got {ft}")
                info.fields.append((f.name, ft))
        # `comptime INC = lambda (x: Int) -> Int: x + 1` (module or struct level, no captures): an ordinary function
        # (a static method in a struct), so `INC(1)` / `Ops.inc(3)` call it
        def lam_fn(name: str, lam: A.Lambda, static: bool) -> Optional[A.FuncDef]:
            if not lam.typed or lam.captures not in (None, []):
                return None
            convs = lam.convs or ["read"] * len(lam.params)
            kinds = lam.kinds or ["normal"] * len(lam.params)
            ps = [A.Param(n, c, t, None, lam.span, k) for (n, t), c, k in zip(lam.params, convs, kinds)]
            return A.FuncDef(name, ps, lam.ret, lam.raises, None, [A.Return(lam.span, lam.body)], A.FuncSpecs(), [],
                             lam.span, is_static=static, metaparams=list(lam.metaparams))
        for i, d in enumerate(list(self.m.decls)):
            if isinstance(d, A.ComptimeDecl) and d.type is None and isinstance(d.value, A.Lambda):
                fd = lam_fn(d.name, d.value, False)
                if fd is not None:
                    # (`comptime ADD_GEN[N: Int] = lambda ...`: the alias's parameters are the function's)
                    fd.metaparams = list(d.params) + fd.metaparams
                    self.m.decls[self.m.decls.index(d)] = fd
            elif isinstance(d, A.StructDef):
                for name, val in list(d.comptimes):
                    fd = lam_fn(name, val, True) if isinstance(val, A.Lambda) else None
                    if fd is not None:
                        d.comptimes.remove((name, val))
                        d.methods.append(fd)
        seen_reflect: list[bool] = []
        A.transform(self.m.decls, lambda e: seen_reflect.append(True) if isinstance(e, A.Name) and e.id == "reflect"
                    else None)
        if seen_reflect and not any(getattr(d, "name", None) == "reflect" for d in self.m.decls
                                    if not isinstance(d, A.Import)):
            self.uses_reflect = True  # `reflect` is a builtin (no import needed); field reflection (`reflect_rewrite`)
        for d in self.m.decls:
            if isinstance(d, A.StructDef) and "ghost" in d.decorators:
                continue
            if isinstance(d, A.StructDef):
                if d.metaparams:
                    self.generic_structs[d.name] = d
                elif any(self.custom_lifecycle_init(m) and not self.fieldwise_copy_move_init(m, d) for m in d.methods):
                    # custom copy/move initializers run at Mojo's copy and move points, which are not modeled: the
                    # struct is only a declaration (its triviality can be queried); using its values is rejected
                    self.decl_only_structs[d.name] = d
                else:
                    self.structs[d.name] = StructInfo(d.name, [], "fieldwise_init" in d.decorators, False, False, d)
            elif isinstance(d, A.ComptimeDecl) and d.params:
                if d.value is None:
                    raise err(d.span, "a parametric comptime needs a value")
                self.param_aliases[d.name] = (d.params, d.value)
                continue
            elif isinstance(d, A.ComptimeDecl):
                if d.value is None:
                    raise err(d.span, "module-level comptime needs a value")
                if d.type is None and isinstance(d.value, A.Name) and d.value.id == "m2v_generic_functype":
                    self.type_aliases[d.name] = A.TypeRef("m2v_genfn", [], d.span)  # a generic function type
                    continue
                if d.type is None and self._is_type_expr(d.value):
                    self.type_aliases[d.name] = self.type_from_expr(d.value)  # `comptime IB = Variant[Int, Bool]`
                    continue
                if d.type is not None and isinstance(d.value, A.ListLit):
                    at = self.resolve_type(d.type)
                    if at.kind == "array" and at.args[0].is_int and len(d.value.elts) == int(at.name):
                        # `comptime A: Array[UInt32, 3] = [1, 2, 3]`: a constant array
                        info = at.args[0].int_info
                        vals = [self.const_eval(x) for x in d.value.elts]
                        if any(isinstance(x, bool) or not info.min <= x <= info.max for x in vals):
                            raise err(d.span, f"array constant elements must be {at.args[0]} values")
                        self.array_consts[d.name] = (at, vals)
                        continue
                if isinstance(d.value, A.StrLit) and (d.type is None or d.type.name in ("String", "StaticString")):
                    self.str_consts[d.name] = d.value.value  # `comptime GREETING = "hi"`: used as the literal
                    continue
                names = self._trait_names(d.value)
                if names is not None:
                    self.trait_aliases[d.name] = names
                    continue
                try:
                    v = self.const_eval(d.value)
                except TranslateError:
                    # not a compile-time integer (a struct, a List, a call...): substituted at each use if pure
                    self.expr_consts[d.name] = (d.type, d.value)
                    continue
                t = self.resolve_type(d.type) if d.type else INT
                if not t.is_int or isinstance(v, bool):
                    raise err(d.span, "only integer comptime values are supported at module level")
                if d.type is not None and not t.int_info.min <= v <= t.int_info.max:
                    raise err(d.span, f"comptime value {v} does not fit in {t}")
                # (an untyped value is an IntLiteral, of arbitrary precision: it may be larger than an Int, as long
                # as each run-time use fits, which the use's literal checks)
                self.consts[d.name] = (t, v)
            elif isinstance(d, A.Import):
                self.check_import(d)
        self.opaque_prelude()
        self.check_unmodeled_uses()
        for name in self.builtin_structs:
            self.fill_struct(self.structs[name], {})
        for d in self.m.decls:
            if isinstance(d, A.StructDef) and not d.metaparams and d.name in self.structs:
                self.fill_struct(self.structs[d.name], {})
            elif isinstance(d, A.FuncDef):
                fd = self.normalize_generic(d)
                if fd.metaparams:
                    self.generic_fns.setdefault(d.name, []).append(fd)
                else:
                    if d.where and not self.where_holds(d.where, {}):
                        if "m2v_opaque" in d.other_decorators:
                            continue  # an opaque overload that does not exist for these parameters
                        raise err(d.span, "a `where` clause that does not hold (Mojo rejects the function)")
                    if "m2v_opaque" in d.other_decorators:
                        try:
                            sig = self.signature(d)
                        except TranslateError as ex:
                            self.opaque_unusable.setdefault(d.name, []).append(ex.msg)
                            continue
                        if not all(self.opaque_value(t, set()) for t in [p.type for p in sig.params] + [sig.ret]):
                            self.opaque_unusable.setdefault(d.name, []).append(
                                "it takes or returns pointers, spans or references")
                            continue
                        self.fns.setdefault(d.name, []).append(sig)
                        continue
                    self.fns.setdefault(d.name, []).append(self.signature(d))
        for name, why in self.opaque_unusable.items():
            # an overload left out could be the one Mojo selects: allowed only if every overload has the same
            # result type, so what proofs know about the result cannot change
            if name in self.fns and self.opaque_same_ret.get(name, False):
                continue
            self.fns.pop(name, None)
            self.unmodeled[name] = f"the opaque stdlib function `{name}` cannot be modeled: {why[0]}"
        for info in list(self.structs.values()):
            self.finish_struct(info)
        for name, group in self.fns.items():
            self._name_overloads(rname(name) if name != "main" else "main", group)
        mains = self.fns.get("main", [])
        if mains and mains[0].raises:
            mains[0].rust = "main_impl"

    MODELED_IMPORTS = {"Set", "Dict", "Optional", "List", "Variant", "vectorize"}

    TYPE_NAMES = {"Variant", "List", "Dict", "Set", "Optional", "Tuple", "Array", "InlineArray", "Bool", "String",
                  "SIMD", "Scalar", "Pointer", "UnsafePointer", "ThinAllocation", "Allocation"}

    def restates_builtin(self, d: object) -> bool:
        """`comptime UInt8 = SIMD[DType.uint8, 1]`, `comptime Scalar[dt: DType] = SIMD[dt, 1]`: a module-level
        alias that defines a builtin name as exactly what it already is (the docs show the definitions this way)."""
        if not isinstance(d, A.ComptimeDecl) or d.value is None or not (d.name in BUILTIN_NAMES or d.name in INT_TYPES):
            return False
        v = d.value
        if d.params:
            return d.name == "Scalar" and len(d.params) == 1 and isinstance(v, A.Subscript) \
                and isinstance(v.value, A.Name) and v.value.id == "SIMD" and len(v.index) == 2 \
                and isinstance(v.index[0], A.Name) and v.index[0].id == d.params[0].name \
                and isinstance(v.index[1], A.IntLit) and v.index[1].value == 1
        try:
            return self.resolve_type(A.TypeRef(d.name, [], d.span)) == self.resolve_type(self.type_from_expr(v))
        except TranslateError:
            return False

    def _is_type_expr(self, e: A.Expr) -> bool:
        if isinstance(e, A.Subscript) and isinstance(e.value, A.Name):
            return e.value.id in self.TYPE_NAMES or e.value.id in self.generic_structs or any(
                isinstance(d, A.StructDef) and d.name == e.value.id and d.metaparams for d in self.m.decls)
        if isinstance(e, A.Name):
            return e.id in self.TYPE_NAMES or e.id in INT_TYPES or e.id in self.type_aliases or any(
                isinstance(d, A.StructDef) and d.name == e.id for d in self.m.decls)
        return False

    RUNTIME_NAMES = {"_run", "create_task", "TaskGroup"}

    vectorize_imported = False
    abort_imported = False

    MEMORY_NAMES = {"alloc", "dealloc", "Layout", "ThinAllocation", "Allocation"}
    memory_imported = False

    ATOMIC_SUFFIXES = {"U8": "UInt8", "U16": "UInt16", "U32": "UInt32", "U64": "UInt64",
                       "I8": "Int8", "I16": "Int16", "I32": "Int32", "I64": "Int64", "Bool": "Bool"}
    M2V_NAMES = {"PCell", "PointsTo", "PPtr", "PtrPointsTo", "TrackedMap"} | \
        {f"PAtomic{k}" for k in ATOMIC_SUFFIXES} | {f"Permission{k}" for k in ATOMIC_SUFFIXES} | \
        {"AtomicCellId", "AtomicInvariant", "open_atomic_invariant"}

    # where each modeled import lives in the stdlib; a name is modeled only if it resolves to that definition
    MODELED_HOMES = {"Set": "std.collections", "Dict": "std.collections", "Optional": "std.collections",
                     "List": "std.collections", "Variant": "std.utils", "vectorize": "std.algorithm",
                     "abort": "std.os", "alloc": "std.memory", "dealloc": "std.memory", "Layout": "std.memory",
                     "OwnedPointer": "std.memory", "ArcPointer": "std.memory", "StringDict": "std.collections",
                     "ThinAllocation": "std.memory", "Allocation": "std.memory",
                     # the prelude's own names, imported explicitly from their home modules
                     "Codepoint": "std.collections.string", "String": "std.collections.string",
                     "StringSlice": "std.collections.string", "StaticString": "std.collections.string",
                     "Array": "std.collections", "StaticTuple": "std.utils"}

    def import_binds(self, d: A.Import) -> list[tuple[str, str]]:
        """(bound name, imported name) pairs of a std import; `*` lists every name the module may export."""
        if not d.names:
            return [(d.alias or d.module.split(".")[0], "")]  # `import std.math` binds `std`
        out = []
        for n, a in d.names:
            if n == "*":
                ex = stdlib_names.exports(d.module)
                if ex is None:
                    raise err(d.span, f"`from {d.module} import *`: module not found in the vendored stdlib")
                out += [(x, x) for x in sorted(ex)]
            else:
                out.append((a or n, n))
        return out

    def modeled_import(self, module: str, bound: str, name: str) -> bool:
        if bound != name or not name:
            return False  # renamed imports and module imports: not modeled
        if module == "std.runtime._asyncrt" and name in self.RUNTIME_NAMES:
            # Mojo's private task runtime (unstable API, modeled on the pinned Mojo 1.2.0; Phase 4a)
            self.runtime_names.add(name)
            return True
        r = stdlib_names.resolve(module, name)
        if r is None:
            return False
        if name in self.TESTING_NAMES and r == stdlib_names.resolve("std.testing", name):
            self.testing_names.add(name)  # Phase D: precise std.testing (`testing_stmt`)
            return True
        if r is not None and r == ("std.math.math", name) and name in ("Floorable", "Ceilable", "Truncable", "CeilDivable"):
            return True  # a trait name (for bounds and `conforms_to`; conformance of builtins is in BUILTIN_CONFORMANCE)
        if r is not None and r[0] == "std.math.constants" and name in self.MATH_CONSTANTS:
            self.math_consts[bound] = self.MATH_CONSTANTS[name]  # an exact FloatLiteral (`pi`, `e`, ...)
            return True
        if name in self.TARGET_QUERIES and r == ("std.sys.info", name):
            self.sys_layout_names.add(name)  # compile-time target queries (`const_eval`)
            return True
        if name in self.TRIVIAL_PREDICATES and r is not None and r[0].startswith("std.traits") and r[1] == name:
            self.trivial_preds[bound] = name  # compile-time Bools (`const_eval`)
            return True
        if name in ("get_function_name", "get_linkage_name") and r == ("std.reflection.type_info", name):
            self.fn_name_queries[bound] = name  # compile-time strings (`fn_name_query`)
            return True
        if name == "simd_width_of" and r == ("std.sys.info", name):
            self.sys_layout_names.add(name)  # a run-time query of the host (`m2v_simd_width`)
            return True
        if name == "CompilationTarget" and r == ("std.sys.info", name):
            return True  # only `CompilationTarget.current()`, the host (as an extra argument of size_of etc.)
        if name == "bit_width_of" and r == ("std.sys.info", name):
            self.sys_layout_names.add(name)  # `bit_width_of[T]()`: a compile-time Int (`const_eval`)
            return True
        if name in ("size_of", "align_of") and r == stdlib_names.resolve("std.sys", name):
            self.sys_layout_names.add(name)  # compile-time layout queries (`layout`)
            return True
        if name in self.BIT_NAMES and r == stdlib_names.resolve("std.bit", name):
            self.bit_names.add(name)  # Phase D: precise std.bit on scalars (`bit_call`)
            return True
        if name in self.MODELED_HOMES and r == stdlib_names.resolve(self.MODELED_HOMES[name], name):
            if name in self.MEMORY_NAMES:
                self.memory_imported = True  # pointers (Phase 4c): verified region model
            elif name == "vectorize":
                self.vectorize_imported = True
            elif name == "abort":
                self.abort_imported = True
            elif name == "OwnedPointer":
                self.owned_imported = True
            elif name == "ArcPointer":
                self.arc_imported = True
            elif name == "StringDict":
                self.stringdict_imported = True
            return True
        # the definition every Mojo program sees without an import: the translator handles it as without the import
        return stdlib_names.is_prelude(module, name)

    def check_import(self, d: A.Import) -> None:
        if d.module == "m2v" and d.names and all(n in self.M2V_NAMES and not a for n, a in d.names):
            self.m2v_imported = True  # mojo2verus's Mojo package: vstd's permissioned cells (Phase 5c)
            return
        if d.module != "std" and not d.module.startswith("std."):
            raise err(d.span, "only imports from the standard library are supported (single-file programs)")
        user = {getattr(x, "name", None) for x in self.m.decls if not isinstance(x, A.Import)}
        for bound, name in self.import_binds(d):
            if bound in user and any(n == "*" for n, _ in d.names):
                continue  # a module-level definition shadows a name of `import *` (observed, Mojo 1.2.0)
            if self.modeled_import(d.module, bound, name):
                continue
            special = (d.module.startswith("std.memory") and name == "ArcPointer") \
                or d.module.startswith("std.atomic")
            if not special and name and bound in self.program_names() \
                    and (self.opaque_function(d, bound, name) or self.opaque_struct(d, bound, name)):
                continue
            if d.module.startswith("std.memory") and name == "ArcPointer":
                # ArcPointer shares one value between copies (mutation through any copy is seen by all)
                msg = ("ArcPointer is not modeled (shared mutable ownership): use m2v.PPtr with permissions for "
                       "shared or linked structures")
            elif d.module.startswith("std.atomic"):
                msg = ("std.atomic is not modeled directly: use m2v.PAtomic* (atomics with verified permissions, "
                       "shared through m2v.AtomicInvariant)")
            elif not name:
                msg = f"`{bound}` (module `{d.module}`) is not modeled: import the names you use"
            else:
                msg = f"`{bound}` (`{name}` from `{d.module}`) is not modeled"
            self.unmodeled.setdefault(bound, msg)

    BINDING_FIELDS = {"name", "names", "target", "targets", "var", "handler_name", "binders"}

    @classmethod
    def bound_names(cls, x: object, out: set[str]) -> set[str]:
        """Every name a declaration binds anywhere inside it (parameters, variables, loop and pattern targets, ...)."""
        if isinstance(x, (list, tuple)):
            for y in x:
                cls.bound_names(y, out)
        elif isinstance(x, A.Assign):
            for t in (x.target.elts if isinstance(x.target, A.TupleLit) else [x.target]):
                if isinstance(t, A.Name):
                    out.add(t.id)
            cls.bound_names(x.value, out)
        elif isinstance(x, A.Lambda):
            out |= {n for n, _ in x.params}
            cls.bound_names(x.body, out)
        elif hasattr(x, "__dataclass_fields__") and not isinstance(x, (Span, A.TypeRef, A.Import)):
            for f in x.__dataclass_fields__:
                v = getattr(x, f)
                if f in cls.BINDING_FIELDS and isinstance(v, str):
                    out.add(v)
                elif f in cls.BINDING_FIELDS and isinstance(v, list) and all(isinstance(y, str) for y in v):
                    out |= set(v)
                else:
                    cls.bound_names(v, out)
        return out

    def program_names(self) -> set[str]:
        """Every name the program's declarations use (computed once)."""
        if self._program_names is None:
            out: set[str] = set()

            def walk(x: object) -> None:
                if isinstance(x, A.Name):
                    out.add(x.id)
                elif isinstance(x, A.TypeRef):
                    out.add(x.name.split(".")[0])  # (a type used only in an annotation is a use too)
                    for a in x.args:
                        walk(a)
                    walk(x.ret)
                    walk(getattr(x, "expr", None))
                elif isinstance(x, (list, tuple)):
                    for y in x:
                        walk(y)
                elif hasattr(x, "__dataclass_fields__") and not isinstance(x, (Span, A.Import)):
                    for f in x.__dataclass_fields__:
                        walk(getattr(x, f))

            walk([x for x in self.m.decls if not isinstance(x, A.Import)])
            self._program_names = out
        return self._program_names

    def opaque_function(self, d: A.Import, bound: str, name: str) -> bool:
        """Phase C: an unmodeled stdlib function the program calls is opaque. Its signature, parsed from the
        vendored source, becomes a `@trusted` declaration with no specification: proofs learn only the types of
        its results, and a `mut` argument may come back with any value. The executable body stops the program
        (`mojo_opaque_unrun`), so a differential run whose output depends on the call is "not comparable"."""
        r = stdlib_names.resolve(d.module, name)
        if r is None or not r[1]:
            return False
        srcs = stdlib_names.signatures(*r)
        if not srcs:
            return False  # a struct, trait or comptime value
        decls = []
        # an overload the front end cannot read is left out only if every overload has the same result type, so
        # that choosing another overload cannot change what proofs know about the result
        rets = {re.sub(r"\s+", " ", src.split("->")[-1].split(":")[0]).strip() if "->" in src else "" for src in srcs}
        for src in srcs:
            try:
                m = build_module(src, f"<std {r[0]}>")
            except Exception:  # noqa: BLE001 - any text the front end cannot read
                if len(rets) > 1:
                    return False
                continue
            if len(m.decls) != 1 or not isinstance(m.decls[0], A.FuncDef):
                return False
            fd = m.decls[0]
            if any(p.convention in ("ref", "out", "deinit") for p in fd.params) or fd.captures or fd.is_async:
                if len(rets) > 1:
                    return False
                continue  # references into the caller and origins are not modeled for opaque calls
            fd.name = bound
            self.make_opaque(fd, f"{r[0]}.{r[1]}", d.span)
            decls.append(fd)
        if not decls:
            return False
        self.m.decls.extend(decls)
        self.opaque_signature_types(decls, r[0])
        self.opaque_fns[bound] = f"{r[0]}.{r[1]}"
        self.opaque_same_ret[bound] = len(rets) <= 1
        return True

    # opaque functions whose result IEEE 754 defines exactly (correctly rounded, or exact): Rust computes the same
    # bits as Mojo, so the translation runs them. Proofs still know nothing about them.
    FLOAT_EXACT = {"std.math.math.sqrt": "{0}.sqrt()", "std.math.math.floor": "{0}.floor()",
                   "std.math.math.ceil": "{0}.ceil()", "std.math.math.trunc": "{0}.trunc()",
                   "std.math.math.copysign": "{0}.copysign({1})"}

    def opaque_body(self, d: A.FuncDef, sig: FnSig) -> Optional[str]:
        tmpl = self.FLOAT_EXACT.get(self.opaque_qual(d))
        if tmpl is None or sig.raises or sig.ret.kind != "float" or not sig.params \
                or any(p.type != sig.ret or p.conv != "read" for p in sig.params) \
                or tmpl.count("{") != len(sig.params):
            return None
        return tmpl.format(*[rname(p.name) for p in sig.params])

    OPAQUE_KINDS = {"int", "bool", "unit", "float", "string", "sstr", "simd", "list", "dict", "set", "optional",
                    "tuple", "array", "variant", "error", "codepoint", "struct"}

    def opaque_value(self, t: RType, seen: set[str]) -> bool:
        """`t` is a plain value an opaque function can receive or return: it reaches no memory outside itself
        (pointers, spans) and holds no ghost state, so the havoc of `mut` arguments is the whole effect."""
        if t.kind not in self.OPAQUE_KINDS:
            return False
        if t.kind == "struct":
            if t.name in seen:
                return True
            info = self.structs.get(t.name)
            if info is None or (info.decl.wf and "m2v_opaque" not in info.decl.decorators):
                # a struct with an invariant (@wf): proofs would assume it of a value the opaque function made
                return False
            # an opaque type's parameters count too (a `Deque[UnsafePointer[...]]` holds pointers)
            return info is not None and all(self.opaque_value(ft, seen | {t.name}) for _, ft in info.fields) \
                and all(self.opaque_value(b, seen | {t.name}) for b in info.tenv.values() if isinstance(b, RType))
        return all(self.opaque_value(a, seen) for a in t.args if isinstance(a, RType))

    # an overload with a variadic parameter loses to every applicable overload without one (Mojo's rule, see
    # `pick`), so leaving out one the front end cannot read never changes which overload a call selects that has
    # an applicable non-variadic one; `pick` then also selects that one
    VARIADIC_SIG = re.compile(r"[(,]\s*(?:var\s+|mut\s+)?\*\s*\w")

    @classmethod
    def make_opaque(cls, fd: A.FuncDef, qual: str, sp: Span) -> None:
        # a default the translator cannot evaluate (`= Self.default_capacity`) becomes a placeholder: the callee is
        # opaque, so the value cannot matter to a proof, and at run time the placeholder stops the program like
        # the call itself would (`m2v_opaque_default` in the prelude)
        def default(e: Optional[A.Expr]) -> Optional[A.Expr]:
            if e is None or isinstance(e, (A.IntLit, A.BoolLit, A.NoneLit, A.StrLit)):
                return e
            if isinstance(e, A.Name) and e.id == "None":
                return A.NoneLit(sp)
            return A.Call(sp, A.Name(sp, "m2v_opaque_default"), [])

        fd.params = [replace(p, default=default(p.default)) for p in fd.params]
        fd.specs = A.FuncSpecs(flags={"trusted"})
        fd.other_decorators = [*fd.other_decorators, "m2v_opaque", f"m2v_qual={qual}"]
        fd.span = sp

    @staticmethod
    def opaque_qual(fd: A.FuncDef) -> str:
        return next((x[9:] for x in fd.other_decorators if x.startswith("m2v_qual=")), fd.name)

    def opaque_struct(self, d: A.Import, bound: str, name: str) -> bool:
        """Phase C, step 2: an unmodeled stdlib struct the program uses is an opaque type. Its header (parameters,
        traits) and its public methods' signatures come from the vendored source; it has no fields the
        translation can see (a Verus `external_body` struct), and every method is opaque like an opaque function.
        A method none of whose overloads can be read or instantiated is absent, so calls to it are rejected."""
        r = stdlib_names.resolve(d.module, name)
        if r is None or not r[1] or bound != name:
            return False
        if r[0].startswith(("std.memory", "std.atomic")):
            return False  # pointer types (values that alias memory) are never opaque values
        src = stdlib_names.struct_source(*r)
        if src is None:
            return False
        header, methods, comptimes = src
        comptimes = [c for c in comptimes if not re.match(r"^\s*comptime\s+_", c)]  # private: not usable
        # `comptime INFO = Self(30)`: a constant of the type itself (an enum-like member): an opaque static getter
        # (`Level.INFO` calls it), since the type's fields are not visible
        self_members = [m.group(1) for c in comptimes
                        if (m := re.match(rf"^\s*comptime\s+([A-Za-z]\w*)\s*=\s*(?:Self|{re.escape(name)})\(", c))]
        comptimes = [c for c in comptimes if not any(re.match(rf"^\s*comptime\s+{n}\b", c) for n in self_members)]
        try:
            m = build_module(header + "\n" + "\n".join(comptimes or ["    pass"]) + "\n", f"<std {r[0]}>")
        except Exception:  # noqa: BLE001 - any text the front end cannot read
            return False
        if len(m.decls) != 1 or not isinstance(m.decls[0], A.StructDef):
            return False
        sd = m.decls[0]
        sd.fields, sd.wf, sd.span = [], [], d.span
        sd.decorators = [*sd.decorators, "m2v_opaque"]
        # a defaulted `H: Hasher` parameter only selects the hash function, which nothing opaque exposes: dropped
        # (methods whose signatures name it are left out, as any method naming an unknown type is)
        sd.metaparams = [mp for mp in sd.metaparams if not (mp.default is not None and "Hasher" in str(mp.kind))]
        groups: dict[str, list[Optional[A.FuncDef]]] = {}
        texts: dict[str, list[str]] = {}  # the signatures of the overloads the front end cannot read
        for ms in methods:
            mname = re.match(r"\s*(?:def|fn)\s+(\w+)", ms)
            if mname is None:
                continue
            try:
                parsed = build_module("struct M2vSkeleton:\n" + ms + "\n        ...\n", f"<std {r[0]}>")
                fd: Optional[A.FuncDef] = parsed.decls[0].methods[0]  # type: ignore[union-attr]
            except Exception:  # noqa: BLE001 - any text the front end cannot read
                if self.VARIADIC_SIG.search(ms):
                    continue  # see VARIADIC_SIG
                fd = None
            if fd is not None and fd.name == "__init__" and len(fd.params) == 1 \
                    and fd.params[0].name in ("copy", "take") and fd.params[0].kind == "kwonly":
                continue  # the copy/move initializer: only `T(copy=x)` selects it, and copies are not modeled
            groups.setdefault(mname.group(1), []).append(fd)
            if fd is None:
                texts.setdefault(mname.group(1), []).append(ms)
        for mname, group in groups.items():
            if mname.startswith("_") and not (mname.startswith("__") and mname.endswith("__")):
                continue  # private
            if len(group) > 1:
                # an `IntLiteral` overload (a compile-time index check) next to the `Int` one: the `Int` one serves
                lit = [fd for fd in group if fd is not None and any(p.type is not None and p.type.name == "IntLiteral"
                                                                    for p in fd.params)]
                if lit and len(lit) < len(group):
                    group = [fd for fd in group if fd not in lit]
            for k, fd in enumerate(group):
                if fd is not None and fd.self_convention == "ref" and fd.ret_ref and not fd.captures:
                    # `def m(ref self, ...) -> ref[self] T`: read as `read self` returning a copy (an opaque value).
                    # Only reads use it: a write through the place is rejected (`m2v_ref_copy`, see `place`)
                    group[k] = replace(fd, self_convention="read", ret_ref=False,
                                       other_decorators=list(fd.other_decorators) + ["m2v_ref_copy"])
            bad = lambda fd: (fd.self_convention in ("ref", "deinit") or fd.captures or fd.is_async  # noqa: E731
                              or any(p.convention in ("ref", "out", "deinit") for p in fd.params))
            unread = [self.sig_text_arity(t) for t in texts.get(mname, [])]
            if any(a is None for a in unread):
                continue  # an overload whose arguments cannot even be counted: the whole name is left out
            group = [fd for fd in group if fd is not None]
            dropped = [fd for fd in group if bad(fd)]
            if (dropped or unread) and len(dropped) < len(group):
                # the modelable overloads stay; a call whose argument count could select a dropped one (Mojo might
                # pick it, with its `ref` effects) is rejected (`m2v_shadow`, checked in `pick`)
                shadow = [self.shadow_desc(fd) for fd in dropped]
                shadow += [{"lo": lo, "hi": hi, "any": True} for lo, hi in unread]  # type: ignore[misc]
                group = [self.add_shadows(fd, shadow) for fd in group if not bad(fd)]
            if any(bad(fd) for fd in group):
                continue  # an overload that cannot be modeled: the whole name is left out
            for fd in group:
                assert fd is not None
                self.make_opaque(fd, f"{r[0]}.{r[1]}.{mname}", d.span)
                sd.methods.append(fd)
        for mn in self_members:
            try:
                parsed = build_module(f"struct M2vSkeleton:\n    @staticmethod\n    def m2v_member_{mn}() -> Self:\n"
                                      "        ...\n", f"<std {r[0]}>")
                fd = parsed.decls[0].methods[0]  # type: ignore[union-attr]
                self.make_opaque(fd, f"{r[0]}.{r[1]}.{mn}", d.span)
                sd.methods.append(fd)
            except Exception:  # noqa: BLE001
                pass
        tparams = [mp for mp in sd.metaparams if mp.kind is not None and mp.kind.name not in ("Int", "Bool", "UInt")
                   and not mp.kind.name[:1].islower()]
        if "__iter__" in groups and len(tparams) == 1 and not any(m.name == "m2v_iter_items" for m in sd.methods):
            # `for x in s` over an opaque collection with one element type: an opaque List of its items (the
            # values and their number are unconstrained; a run stops "not comparable"); read-only iteration only
            try:
                parsed = build_module(f"struct M2vSkeleton:\n    def m2v_iter_items(self) -> List[{tparams[0].name}]:\n"
                                      "        ...\n", f"<std {r[0]}>")
                fd = parsed.decls[0].methods[0]  # type: ignore[union-attr]
                self.make_opaque(fd, f"{r[0]}.{r[1]}.__iter__", d.span)
                sd.methods.append(fd)
            except Exception:  # noqa: BLE001
                pass
        for fname, ftext in stdlib_names.struct_fields(*r):
            # a public field: an opaque getter `m2v_field_<name>(self)`, which `x.name` reads go through
            try:
                parsed = build_module(f"struct M2vSkeleton:\n    def m2v_field_{fname}(self) -> {ftext}:\n        ...\n",
                                      f"<std {r[0]}>")
                fd = parsed.decls[0].methods[0]  # type: ignore[union-attr]
            except Exception:  # noqa: BLE001 - any text the front end cannot read
                continue
            self.make_opaque(fd, f"{r[0]}.{r[1]}.{fname}", d.span)
            sd.methods.append(fd)
        self.m.decls.append(sd)
        self.opaque_types.add(bound)
        self.opaque_signature_types(sd.methods, r[0])
        return True

    @staticmethod
    def sig_text_arity(text: str) -> Optional[tuple[int, int]]:
        """(required, total) argument count of a signature's text, `self` excluded and keyword arguments counted;
        None when the parameter list cannot be split."""
        m = re.search(r"\]?\s*\((.*)\)", text[text.find("("):] if "[" not in text.split("(")[0] else
                      text[text.find("](") + 1:] if "](" in text else text, re.S)
        if not m:
            return None
        parts, depth, cur = [], 0, ""
        for ch in m.group(1):
            depth += ch in "([{"
            depth -= ch in ")]}"
            if ch == "," and depth == 0:
                parts.append(cur)
                cur = ""
            else:
                cur += ch
        parts.append(cur)
        lo = hi = 0
        for q in (x.strip() for x in parts):
            if not q or q in ("*", "/") or re.match(r"^(?:out|mut|ref|deinit|var|read)?\s*self\b", q):
                continue
            if q.startswith("*"):
                return (lo, 10 ** 6)
            hi += 1
            lo += "=" not in q
        return lo, hi

    def opaque_signature_types(self, fds: list[A.FuncDef], module: str) -> None:
        """Stdlib structs named in opaque signatures (`location: Optional[SourceLocation] = None`) become opaque
        types too, resolved where the signature is written. A name the translator gives a meaning, or the program
        defines, is left alone."""
        user = {getattr(x, "name", None) for x in self.m.decls}
        names: set[str] = set()

        def walk(t: Optional[A.TypeRef]) -> None:
            if t is None:
                return
            names.add(t.name.split(".")[0])
            for a in t.args:
                walk(a)
            walk(t.ret)

        for fd in fds:
            local = {mp.name for mp in fd.metaparams}
            for p in fd.params:
                walk(p.type)
            walk(fd.ret)
            names -= local
        for n in sorted(names):
            if n in user or n in self.opaque_types or n in translator_names() or n in self.structs \
                    or n in self.traits or not n[:1].isupper():
                continue
            if stdlib_names.struct_source(*(stdlib_names.resolve(module, n) or ("", ""))) is None:
                continue
            self.opaque_struct(A.Import(module, [(n, None)], Span(self.m.file, 1, 0)), n, n)

    def opaque_prelude(self) -> None:
        """Prelude functions (visible without an import) that the program calls and the translator does not model
        (`pow`, `round`, `divmod`, `hash`, `input`, ...) are opaque, like imported ones. A name the translator gives
        a meaning anywhere (`translator_names`) is left to it; user definitions shadow the prelude."""
        user = {getattr(x, "name", None) for x in self.m.decls}
        sp = Span(self.m.file, 1, 0)
        for name in sorted(self.program_names()):
            if name in user or name in self.unmodeled or name in self.opaque_fns or name in translator_names():
                continue
            r = stdlib_names.resolve("std.prelude", name)
            if r is not None and r[1]:
                self.opaque_function(A.Import("std.prelude", [(name, None)], sp), name, name)

    def check_unmodeled_uses(self) -> None:
        """Reject the uses of unmodeled imported names. A name the translator gives a meaning (a builtin, a prelude
        type, a specification keyword; `translator_names`) is rejected at every use. Another name is rejected where a
        declaration uses it without binding it; where it binds it, the binding is a local the translator scopes as
        usual, and an out-of-scope use fails name resolution (`unknown_name`)."""
        if not self.unmodeled:
            return
        clash = {n for n in self.unmodeled if n in translator_names()}

        def walk(x: object, local: set[str]) -> None:
            if isinstance(x, A.Name) and x.id in self.unmodeled and (x.id in clash or x.id not in local):
                raise err(x.span, self.unmodeled[x.id])
            if isinstance(x, A.TypeRef):
                head = x.name.split(".")[0]
                if head in self.unmodeled and (head in clash or head not in local):
                    raise err(x.span or Span(self.m.file, 1, 0), self.unmodeled[head])
            if isinstance(x, (list, tuple)):
                for y in x:
                    walk(y, local)
            elif hasattr(x, "__dataclass_fields__") and not isinstance(x, Span):
                for f in x.__dataclass_fields__:
                    walk(getattr(x, f), local)

        for d in self.m.decls:
            if not isinstance(d, A.Import):
                walk(d, self.bound_names(d, set()))

    def unknown_name(self, sp: Span, kind: str, name: str) -> Unsupported:
        if name in self.unmodeled:
            return err(sp, self.unmodeled[name])
        if name in self.decl_only_structs:
            return err(sp, f"values of `{name}`: custom copy/move initializers are not supported (the synthesized "
                           "ones are)")
        return err(sp, f"unknown {kind} `{name}`")

    @staticmethod
    def origin_mut_params(d: A.FuncDef) -> A.FuncDef:
        """`origin_of(p).mut` of a `ref` argument `p` depends on the caller's argument: each such query becomes an
        infer-only Bool parameter `m2v_om_p`, bound at each call from the argument's mutability."""
        refs = {p.name for p in d.params if p.convention == "ref"}
        found: list[str] = []

        def q(e: A.Expr) -> Optional[A.Expr]:
            if isinstance(e, A.Attribute) and e.attr == "mut" and isinstance(e.value, A.Call) \
                    and isinstance(e.value.func, A.Name) and e.value.func.id == "origin_of" and len(e.value.args) == 1 \
                    and isinstance(e.value.args[0], A.Name) and e.value.args[0].id in refs:
                n = e.value.args[0].id
                if n not in found:
                    found.append(n)
                return A.Name(e.span, f"m2v_om_{n}")
            return None
        if not refs:
            return d
        body = A.transform(d.body, q)
        if not found:
            return d
        extra = [A.MetaParam(f"m2v_om_{n}", A.TypeRef("Bool", [], d.span), None, d.span, infer_only=True) for n in found]
        return replace(d, body=body, metaparams=extra + list(d.metaparams))

    def normalize_generic(self, d: A.FuncDef) -> A.FuncDef:
        """`x: Some[Trait]` arguments become implicit compile-time parameters, and so does every unbound part of
        an argument type (automatic parameterization): `x: SIMD` / `SIMD[...]`, `x: Fudge[5, ...]`,
        `x: Fudge[_, cream=6]`. Each is an infer-only parameter, bound from the argument at the call. `type_of(x)`
        is x's (rewritten) type, and `x.dtype` / `x.length` / `x.<param>` name the parameters."""
        d = self.origin_mut_params(d)
        extra: list[A.MetaParam] = []
        params = []
        amap: dict[tuple[str, str], str] = {}
        metas = {mp.name for mp in d.metaparams}
        writer_params = {mp.name for mp in d.metaparams if mp.kind.name == "Writer" and not mp.kind.args}
        dropped: set[str] = set()
        for p in d.params:
            if p.type is not None and p.type.name == "Some" and [a.name for a in p.type.args] == ["Writer"]:
                params.append(replace(p, type=A.TypeRef("m2v_Writer", [], p.span)))  # the writer of `write_to`
                continue
            if p.type is not None and p.type.name in writer_params and not p.type.args and d.name == "write_to":
                # `write_to[W: Writer](self, mut writer: W)`: the same writer
                params.append(replace(p, type=A.TypeRef("m2v_Writer", [], p.span)))
                dropped.add(p.type.name)
                continue
            if p.type is not None and p.type.name == "Some":
                if len(p.type.args) != 1:
                    raise err(p.span, "Some[...] takes one trait or function type")
                mp = A.MetaParam(f"m2v_some_{p.name}", p.type.args[0], None, p.span)
                extra.append(mp)
                p = replace(p, type=A.TypeRef(mp.name, [], p.span))
            elif p.type is not None:
                nt, new, am = self.unbind_type(p.type, p.name, metas)
                if new or am:
                    extra.extend(new)
                    amap.update({(p.name, k): v for k, v in am.items()})
                    p = replace(p, type=nt)
            params.append(p)
        ptypes = {p.name: p.type for p in params if p.type is not None}

        def resolve_type_of(t: Optional[A.TypeRef]) -> Optional[A.TypeRef]:
            if t is None:
                return None
            if t.name == "type_of" and isinstance(t.expr, A.Name) and t.expr.id in ptypes:
                return ptypes[t.expr.id]
            if t.args:
                args = [resolve_type_of(a) for a in t.args]
                if any(a is not b for a, b in zip(args, t.args)):
                    return replace(t, args=args)
            return t
        params = [replace(p, type=resolve_type_of(p.type)) if p.type is not None else p for p in params]
        ret = resolve_type_of(d.ret)
        if not extra and not amap and ret is d.ret and all(a is b for a, b in zip(params, d.params)):
            return d

        def attr(e: A.Expr) -> Optional[A.Expr]:
            if isinstance(e, A.Attribute) and isinstance(e.value, A.Name) and (e.value.id, e.attr) in amap:
                return A.Name(e.span, amap[(e.value.id, e.attr)])
            return None

        def tattr(t: A.TypeRef) -> Optional[A.TypeRef]:
            k = tuple(t.name.split(".", 1))
            return replace(t, name=amap[k]) if k in amap and not t.args else None  # `SIMD[v.dtype, ...]`
        kept = [mp for mp in d.metaparams if mp.name not in dropped]
        out = replace(d, params=params, ret=ret, metaparams=list(extra if not kept else [])
                      + kept + list(extra if kept else []))
        if amap:
            out = replace(out, params=A.transform(out.params, attr, ft=tattr), ret=A.transform(out.ret, attr, ft=tattr),
                          body=A.transform(out.body, attr, ft=tattr), specs=A.transform(out.specs, attr, ft=tattr))
        return out

    def unbind_type(self, t: A.TypeRef, pname: str, metas: set[str]) -> tuple[A.TypeRef, list[A.MetaParam], dict[str, str]]:
        """The argument type with each unbound parameter replaced by a fresh infer-only parameter, those
        parameters, and the attribute names (`dtype`, `length`, a struct parameter's name) that denote them."""
        sp = t.span
        fresh = lambda what: f"m2v_u_{pname}_{what}"  # noqa: E731
        new: list[A.MetaParam] = []
        am: dict[str, str] = {}

        def meta(what: str, kind: str) -> A.TypeRef:
            name = fresh(what)
            new.append(A.MetaParam(name, A.TypeRef(kind, [], sp), None, sp, infer_only=True))
            return A.TypeRef(name, [], sp)
        if t.name in ("SIMD", "Scalar"):
            args = list(t.args)
            if t.name == "SIMD" and (not args or [a.name for a in args] == ["..."]):
                args = [A.TypeRef("_", [], sp), A.TypeRef("_", [], sp)]
            if t.name == "Scalar" and not args:
                args = [A.TypeRef("_", [], sp)]
            out = []
            for i, a in enumerate(args):
                what = "dtype" if i == 0 else "length"
                if a.name in ("_", "..."):
                    a = meta(what, "DType" if i == 0 else "SIMDLength")
                if a.name in metas or a.name.startswith("m2v_u_"):
                    am[what] = a.name
                    if what == "length":
                        am["size"] = a.name
                out.append(a)
            if t.name == "SIMD" and len(out) == 1:
                out.append(meta("length", "SIMDLength"))
                am["length"] = am["size"] = out[-1].name
            return (replace(t, args=out) if out != t.args else t), new, am
        sd = next((x for x in self.m.decls if isinstance(x, A.StructDef) and x.name == t.name and x.metaparams), None)
        if sd is None:
            return t, new, am
        pos = [a for a in t.args if "=" not in a.name]
        kws = {a.name.split("=", 1)[0]: a.name.split("=", 1)[1] for a in t.args if "=" in a.name}
        if t.args and all(a.name not in ("_", "...") for a in pos) and all(v != "_" for v in kws.values()):
            for mp, a in zip(sd.metaparams, pos):
                if a.name in metas:
                    am[mp.name] = a.name
            return t, new, am
        rest = not t.args or any(a.name == "..." for a in pos)
        out = []
        for i, mp in enumerate(sd.metaparams):
            a = pos[i] if i < len(pos) and pos[i].name != "..." else None
            if a is None and mp.name in kws:
                a = A.TypeRef(kws[mp.name], [], sp) if kws[mp.name] != "_" else A.TypeRef("_", [], sp)
            if a is None:
                if not rest and mp.default is not None:
                    a = self.type_from_expr(mp.default) if not isinstance(mp.default, A.TypeRef) else mp.default
                else:
                    a = A.TypeRef("_", [], sp)
            if a.name == "_":
                a = meta(mp.name, mp.kind.name)
            if a.name in metas or a.name.startswith("m2v_u_"):
                am[mp.name] = a.name
            out.append(a)
        return replace(t, args=out), new, am

    @staticmethod
    def custom_lifecycle_init(m: A.FuncDef) -> Optional[str]:
        """"copy" for `__init__(out self, *, copy: Self)`, "move" for `(out self, *, deinit take: Self)`."""
        if m.name != "__init__" or len(m.params) != 1 or m.params[0].kind != "kwonly":
            return None
        p = m.params[0]
        if p.convention == "deinit" or p.name in ("move", "take"):
            return "move"
        return "copy" if p.name == "copy" else None

    TRIVIAL_PREDICATES = {"IsTriviallyCopyable": "copy", "IsTriviallyMovable": "move",
                          "IsTriviallyDeinitable": "deinit"}

    def trivially(self, what: str, t: A.TypeRef, seen: frozenset = frozenset()) -> bool:
        """Mojo's `IsTrivially{Copyable,Movable,Deinitable}[T]` (observed, docs/semantics-facts.md): scalars, SIMD,
        Codepoint and StaticString are trivial; String, List and Dict move trivially only; a struct is trivial when
        it has no custom initializer / destructor for that operation (even one equivalent to the synthesized one)
        and its fields are (copies need Copyable). Other types are rejected."""
        n = t.name
        d = self.decl_only_structs.get(n) or next((x for x in self.m.decls if isinstance(x, A.StructDef)
                                                   and x.name == n and not x.metaparams), None)
        if d is not None and not t.args:
            if n in seen:
                raise err(t.span, f"a recursive struct `{n}` in a triviality query")
            if what == "copy" and not ({"Copyable", "ImplicitlyCopyable"} & set(self.trait_closure([x.name for x in d.traits])
                                                                               + [x.name for x in d.traits])):
                return False
            if what in ("copy", "move") and any(self.custom_lifecycle_init(m) == what for m in d.methods):
                return False
            if what == "deinit" and any(m.name in ("__deinit__", "__del__") for m in d.methods):
                return False
            return all(f.type is not None and self.trivially(what, f.type, seen | {n}) for f in d.fields)
        if n in ("StaticString", "StringLiteral") and not t.args:
            return True
        rt = self.resolve_type(t)
        if rt.kind == "struct" and rt.name != n and not rt.args:
            return self.trivially(what, A.TypeRef(rt.name, [], t.span), seen)  # a parameter bound to a struct
        if rt.is_int or rt == BOOL or rt.kind in ("float", "simd", "codepoint"):
            return True
        if (rt == STRING and n == "String") or rt.kind in ("list", "dict"):
            return what == "move"  # (a parameter bound to String may be a StaticString, modeled the same: rejected)
        if rt.kind in ("array", "optional") and rt.args and isinstance(rt.args[0], RType) \
                and (rt.args[0].is_int or rt.args[0] == BOOL or rt.args[0].kind in ("float", "codepoint")):
            return True  # (observed for Array[Int, 3] and Optional[Int])
        raise err(t.span, f"{ {'copy': 'IsTriviallyCopyable', 'move': 'IsTriviallyMovable', 'deinit': 'IsTriviallyDeinitable'}[what]}"
                          f"[{rt}] is not modeled")

    @staticmethod
    def fieldwise_copy_move_init(m: A.FuncDef, d: A.StructDef) -> bool:
        """`__init__(out self, *, copy: Self)` / `(out self, *, deinit take: Self)` whose body assigns every field
        from the source's field (`copy.f`, `copy.f.copy()`, `take.f^`) once: the same as the synthesized copy or
        move, so it is not translated (any other body is rejected: Mojo's copy points would be observable)."""
        if m.name != "__init__" or len(m.params) != 1 or m.params[0].kind != "kwonly":
            return False
        p = m.params[0]
        if p.name not in ("copy", "move", "take") and p.convention != "deinit":
            return False
        if p.type is None or p.type.name not in ("Self", d.name):
            return False
        want = {f.name for f in d.fields}
        seen = set()
        for st in m.body:
            if not (isinstance(st, A.Assign) and isinstance(st.target, A.Attribute)
                    and isinstance(st.target.value, A.Name) and st.target.value.id == "self"):
                return False
            v = st.value
            if isinstance(v, A.Transfer):
                v = v.value
            if isinstance(v, A.Call) and isinstance(v.func, A.Attribute) and v.func.attr == "copy" and not v.args:
                v = v.func.value
            if not (isinstance(v, A.Attribute) and isinstance(v.value, A.Name) and v.value.id == p.name
                    and v.attr == st.target.attr) or st.target.attr in seen:
                return False
            seen.add(st.target.attr)
        return seen == want

    def struct_methods(self, d: A.StructDef) -> list[A.FuncDef]:
        """The struct's methods plus default methods from its traits; trait specs are inherited (§6)."""
        methods = [m for m in d.methods if not self.fieldwise_copy_move_init(m, d)]
        for tname in self.trait_closure([t.name for t in d.traits]):
            tr = self.traits[tname]
            for tm in tr.methods:
                own = [m for m in methods if m.name == tm.name]
                if not own:
                    if tm.required:
                        raise err(d.span, f"`{d.name}` does not implement `{tname}.{tm.name}`")
                    methods.append(copy.deepcopy(tm))
                    continue
                for i, m in enumerate(methods):
                    if m.name == tm.name and (tm.specs.ensures or tm.specs.requires):
                        # The trait's specs talk about the trait's parameter names; the impl may rename them,
                        # so they are bound by position (as in Verus).
                        if len(m.params) != len(tm.params):
                            raise err(m.span, f"`{d.name}.{m.name}` has {len(m.params)} parameters, "
                                              f"`{tname}.{tm.name}` has {len(tm.params)}")
                        ren = {tp.name: mp.name for tp, mp in zip(tm.params, m.params) if tp.name != mp.name}
                        sp = copy.copy(m.specs)
                        sp.ensures = list(m.specs.ensures) + [rename_free(x, ren) for x in tm.specs.ensures]
                        if not m.specs.requires:
                            sp.requires = [rename_free(x, ren) for x in tm.specs.requires]
                        methods[i] = replace(m, specs=sp)
        return methods

    def trait_closure(self, names: list[str]) -> list[str]:
        out: list[str] = []
        todo = list(names)
        while todo:
            n = todo.pop()
            if n in self.traits and n not in out:
                out.append(n)
                todo.extend(p.name for p in self.traits[n].parents)
        return out

    def fill_struct(self, info: StructInfo, tenv: dict[str, Binding]) -> None:
        d = info.decl
        saved = (self.tenv, self.cur_struct)
        self.tenv, self.cur_struct = tenv, info.name
        info.tenv = tenv
        try:
            traits = set()
            for t in d.traits:
                if t.name.startswith("not ") and not t.args:
                    info.opted_out.add(t.name[4:])  # `struct Handle(not Movable)`: an explicit opt-out
                    continue
                if t.name in d.trait_where:
                    # conditional conformance: only where the condition holds for this instantiation (decided
                    # like a function's `where`; undecidable conditions are rejected)
                    if not self.where_holds([d.trait_where[t.name]], {}):
                        info.opted_out |= set(self.trait_list(t))  # `Movable where False`: an explicit opt-out
                        continue
                traits |= set(self.trait_list(t))
            info.traits = set(self.trait_closure(sorted(traits))) | traits
            self.struct_comptimes(info)
            info.fields = [(f.name, self.resolve_type(f.type)) for f in d.fields]
            info.implicitly_copyable = bool(traits & {"ImplicitlyCopyable", "TrivialRegisterPassable"})
            info.copyable = info.implicitly_copyable or "Copyable" in traits
            opaque = "m2v_opaque" in d.decorators
            shadows: dict[str, list[dict]] = {}
            for m in self.struct_methods(d):
                try:
                    m = self.normalize_generic(m)
                    if m.metaparams:
                        info.generic_methods.setdefault(m.name, []).append(m)  # instantiated per call (§7)
                        continue
                    if m.where and not self.where_holds(m.where, {}):
                        continue  # a conditional method (`where conforms_to(T, ...)`): absent from this instance
                    sig = self.signature(m, struct=info.name)
                except TranslateError:
                    if not opaque:
                        raise
                    # an opaque type's overload whose signature does not translate is left out; the others stay,
                    # and a call that could match it is rejected (`m2v_shadow`, checked in `pick`), so a call never
                    # picks a different overload than Mojo would
                    shadows.setdefault(m.name, []).append(self.shadow_desc(m))
                    continue
                if sig.is_init:
                    info.inits.append(sig)
                else:
                    info.methods.setdefault(m.name, []).append(sig)
            for name, sh in shadows.items():
                for g in (info.inits if name == "__init__" else info.methods.get(name, [])):
                    g.decl = self.add_shadows(g.decl, sh)
                if name in info.generic_methods:
                    info.generic_methods[name] = [self.add_shadows(g, sh) for g in info.generic_methods[name]]
        finally:
            self.tenv, self.cur_struct = saved

    def finish_struct(self, info: StructInfo) -> None:
        info.is_copy = info.implicitly_copyable and all(t.trivial for _, t in info.fields)
        info.copy_ok = info.copyable and all(self._copyable_field(t) for _, t in info.fields)
        if "m2v_opaque" in info.decl.decorators:
            info.is_copy = False  # copies go through the opaque `m2v_copy` (`struct`)
            info.copy_ok = info.copyable
        for mname, group in info.methods.items():
            self._name_overloads(rname(mname), group)
        for k, sig in enumerate(info.inits):
            sig.rust = "new" if len(info.inits) == 1 else f"new_{k}"
