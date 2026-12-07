"""Emitter mixin: Ghost heaps, untracked memory, function values, struct-keyed Dicts and Sets, linear ghost
tokens, and Spans."""

from __future__ import annotations

import os
import re
from dataclasses import replace
from typing import Optional, Union

from .. import spans_rs, ast as A
from ..parse import Span
from ..types import BOOL, BYTE, ERROR, INT, INT_TYPES, SPECINT, SSTR, STRING, UNIT, RType, list_of, seq_of, simd_of
from .. import simd_rs
from .common import (Binding, Ctx, FnRef, FnSig, LocalExprConst, PreludeRaise, SpanRec, StructInfo, TokenInfo,
                     TranslateError, Var, binding_key, err, rname)


class MemoryMixin:
    # ---- ghost heaps (untracked memory): effects, hidden parameters, arguments

    @staticmethod
    def fn_key(sig: Optional[FnSig]) -> Optional[str]:
        return None if sig is None else f"{sig.owner or ''}::{sig.rust}"

    def cur_key(self, ctx: Ctx) -> Optional[str]:
        return ctx.hkey if ctx.hkey is not None else self.fn_key(ctx.sig)

    @staticmethod
    def heap_tkey(rs: str) -> str:
        return re.sub(r"[^A-Za-z0-9]", "_", rs)

    def _heap_ref(self, tk: str, write: bool, ctx: Ctx) -> str:
        n = f"m2v_heap_{tk}"
        if tk in ctx.heap_owned:
            return f"Tracked(&mut {n})" if write else f"Tracked(&{n})"
        return f"Tracked(&mut *{n})" if write else f"Tracked(&*{n})"

    def heap(self, et: RType, write: bool, ctx: Ctx, kill: bool = False) -> str:
        """The ghost heap argument of an untracked-memory operation on elements of type `et` (recorded as a direct
        effect of the current function). `kill`: the operation may leave a cell uninitialized or free a block
        (so the default frame does not promise that initialized cells and live blocks stay so)."""
        rs = et.rust()
        tk = self.heap_tkey(rs)
        key = self.cur_key(ctx)
        if key is not None:
            d = self.heap_direct.setdefault(key, {})
            old = d.get(tk, (rs, False, False))
            d[tk] = (rs, write or old[1], kill or old[2])
        if not self._peeking and self.heap_effects and key is not None and tk not in ctx.heap_owned \
                and tk not in self.heap_effects.get(key, {}):
            raise err(Span(self.m.file, 1, 0), f"internal: heap {rs} not threaded into {key}")
        return self._heap_ref(tk, write, ctx)

    def heap_args(self, callee: str, ctx: Ctx) -> list[str]:
        """The heaps a call of `callee` passes on (its effects), recorded as a call edge."""
        key = self.cur_key(ctx)
        if key is not None:
            self.heap_edges.setdefault(key, set()).add(callee)
        return [self._heap_ref(tk, eff[1], ctx) for tk, eff in sorted(self.heap_effects.get(callee, {}).items())]

    def heap_params(self, key: Optional[str]) -> list[str]:
        return [f"Tracked(m2v_heap_{tk}): Tracked<&{'mut ' if eff[1] else ''}M2vHeap<{eff[0]}>>"
                for tk, eff in sorted(self.heap_effects.get(key or "", {}).items())]

    def heap_frame(self, tk: str, kill: bool, h0: str, h1: str, mods: list[str]) -> list[str]:
        """What every change to a ghost heap keeps: block lengths; without frees or deinitializations, the live
        blocks and initialized cells; with @modifies, the contents of every other block. (Verified, not assumed:
        these are postconditions and loop invariants Verus checks against the function body.)"""
        out = [f"forall|b: u64| #![trigger {h1}.blocks[b]] {h0}.blocks.dom().contains(b) && {h1}.blocks.dom().contains(b)"
               f" ==> {h1}.blocks[b].len() == {h0}.blocks[b].len()"]
        if not kill:
            out.append(f"{h0}.blocks.dom().subset_of({h1}.blocks.dom())")
            out.append(f"forall|b: u64, i: int| #![trigger {h1}.blocks[b][i]] {h0}.blocks.dom().contains(b) && 0 <= i < "
                       f"{h0}.blocks[b].len() && {h0}.blocks[b][i] is Some ==> {h1}.blocks[b][i] is Some")
        if mods is not None:
            others = "".join(f" && b != ({m}).blk" for m in mods)
            out.append(f"forall|b: u64| #![trigger {h1}.blocks[b]] {h0}.blocks.dom().contains(b){others} ==> "
                       f"{h1}.blocks.dom().contains(b) && {h1}.blocks[b] == {h0}.blocks[b]")
        return out

    def heap_mods(self, sig: FnSig, ctx: Ctx) -> Optional[dict[str, list[str]]]:
        """@modifies(p, ...): per heap, the pointers whose blocks may change (their entry values); None without it."""
        if not sig.decl.specs.modifies:
            return None
        out: dict[str, list[str]] = {}
        saved = (ctx.in_spec, ctx.spec_clause)
        ctx.in_spec, ctx.spec_clause = True, "ensures_old"
        try:
            for m in sig.decl.specs.modifies:
                mt = self.peek_type(m, ctx)
                if mt is None or mt.kind != "raw":
                    raise err(m.span, "@modifies takes untracked pointers (the blocks a function may change)")
                mc, _ = self.expr(m, ctx)
                out.setdefault(self.heap_tkey(self.raw_base(mt).rust()), []).append(mc)
        finally:
            ctx.in_spec, ctx.spec_clause = saved
        return out

    def heap_ensures(self, sig: FnSig, ctx: Ctx) -> list[str]:
        if sig.mode != "exec" or (sig.owner is None and sig.rust in ("main", "main_impl")):
            return []
        mods = self.heap_mods(sig, ctx)
        out: list[str] = []
        for tk, (rs, w, kill) in sorted(self.heap_effects.get(self.fn_key(sig) or "", {}).items()):
            if w:
                n = f"m2v_heap_{tk}"
                out += self.heap_frame(tk, kill, f"old({n})", f"final({n})",
                                       (mods.get(tk, []) if mods is not None else None))  # type: ignore[arg-type]
        return out

    def heap_loop_invariants(self, ctx: Ctx) -> list[str]:
        sig = ctx.sig
        if sig is None or ctx.mode != "exec" or not self.heap_effects:
            return []
        out: list[str] = []
        mods = self.heap_mods(sig, ctx) if sig.decl.specs.modifies else None
        for tk, (rs, w, kill) in sorted(self.heap_effects.get(self.cur_key(ctx) or "", {}).items()):
            if w and tk not in ctx.heap_owned:
                n = f"m2v_heap_{tk}"
                out += self.heap_frame(tk, kill, f"old({n})", n,
                                       (mods.get(tk, []) if mods is not None else None))  # type: ignore[arg-type]
        return out

    def heap_requires(self, sig: FnSig, ctx: Ctx) -> list[str]:
        """Inferred preconditions (only stronger, so sound): an untracked pointer argument the body dereferences at
        constant offsets must be live with those cells inside its block, and the cells it reads (when the body never
        writes through it) initialized. Skipped for an argument the program's own @requires mention."""
        if sig.mode != "exec" or not self.heap_effects:
            return []
        effects = self.heap_effects.get(self.fn_key(sig) or "", {})
        mentioned: set[str] = set()
        A.transform(sig.decl.specs.requires, lambda x: mentioned.add(x.id) if isinstance(x, A.Name) else None)
        out: list[str] = []
        for p in sig.params:
            if p.type.kind != "raw" or p.name in mentioned or p.hidden is not None:
                continue
            reads: set[int] = set()
            writes: list[bool] = []
            ks: set[int] = set()

            def walk(x: object, target: bool = False) -> None:
                if isinstance(x, A.Subscript) and isinstance(x.value, A.Name) and x.value.id == p.name:
                    k = 0 if not x.index else (x.index[0].value if isinstance(x.index[0], A.IntLit) else None)
                    if k is not None and k >= 0:
                        ks.add(k)
                        (writes.append(True) if target else reads.add(k))
                    for i in x.index:
                        walk(i)
                    return
                if isinstance(x, A.Call) and isinstance(x.func, A.Attribute) and isinstance(x.func.value, A.Name) \
                        and x.func.value.id == p.name and x.func.attr in ("unsafe_write", "init_pointee_move",
                                                                         "init_pointee_copy", "unsafe_store"):
                    ks.add(0)
                    writes.append(True)
                if isinstance(x, (A.Assign, A.AugAssign)):
                    walk(x.target, True)
                    walk(x.value)
                    if isinstance(x, A.AugAssign):
                        walk(x.target)
                    return
                if isinstance(x, A.Attribute) and target:
                    walk(x.value, True)
                    return
                if isinstance(x, (list, tuple)):
                    for y in x:
                        walk(y, target)
                elif hasattr(x, "__dataclass_fields__") and not isinstance(x, (Span, A.TypeRef)):
                    for fl in x.__dataclass_fields__:
                        walk(getattr(x, fl))

            walk(sig.decl.body)
            tk = self.heap_tkey(self.raw_base(p.type).rust())
            if not ks or tk not in effects:
                continue
            n, pn = f"m2v_heap_{tk}", rname(p.name)
            out.append(f"{n}.live({pn}) && 0 <= {pn}.off && {n}.len({pn}) <= i64::MAX && {n}.cells({pn}) > {max(ks)}")
            if not writes:
                out += [f"{n}.init({pn}, {k})" for k in sorted(reads)]
        return out

    @staticmethod
    def heap_closure(direct: dict, edges: dict) -> dict:
        eff = {k: dict(v) for k, v in direct.items()}
        changed = True
        while changed:
            changed = False
            for k, cs in edges.items():
                mine = eff.setdefault(k, {})
                for c in cs:
                    for tk, (rs, w, kl) in eff.get(c, {}).items():
                        old = mine.get(tk)
                        new = (rs, w or (old[1] if old else False), kl or (old[2] if old else False))
                        if old != new:
                            mine[tk] = new
                            changed = True
        return {k: v for k, v in eff.items() if v}

    # DType values at run time (observed, Mojo 1.2: name, then is_signed, is_unsigned, is_integral,
    # is_floating_point, is_numeric, is_half_float, is_float8); the code is the index
    DTYPE_TABLE = [
        ("bool", False, False, False, False, False, False, False),
        ("int", True, False, True, False, True, False, False),
        ("uint", False, True, True, False, True, False, False),
        ("uint8", False, True, True, False, True, False, False),
        ("int8", True, False, True, False, True, False, False),
        ("uint16", False, True, True, False, True, False, False),
        ("int16", True, False, True, False, True, False, False),
        ("uint32", False, True, True, False, True, False, False),
        ("int32", True, False, True, False, True, False, False),
        ("uint64", False, True, True, False, True, False, False),
        ("int64", True, False, True, False, True, False, False),
        ("uint128", False, True, True, False, True, False, False),
        ("int128", True, False, True, False, True, False, False),
        ("uint256", False, True, True, False, True, False, False),
        ("int256", True, False, True, False, True, False, False),
        ("float4_e2m1fn", True, False, False, True, False, False, False),
        ("float6_e2m3fn", True, False, False, True, False, False, False),
        ("float6_e3m2fn", True, False, False, True, False, False, False),
        ("float8_e8m0fnu", True, False, False, True, False, False, True),
        ("float8_e3m4", True, False, False, True, True, False, True),
        ("float8_e4m3fn", True, False, False, True, True, False, True),
        ("float8_e4m3fnuz", True, False, False, True, True, False, True),
        ("float8_e5m2", True, False, False, True, True, False, True),
        ("float8_e5m2fnuz", True, False, False, True, True, False, True),
        ("bfloat16", True, False, False, True, True, True, False),
        ("float16", True, False, False, True, True, True, False),
        ("float32", True, False, False, True, True, False, False),
        ("float64", True, False, False, True, True, False, False),
    ]
    DTYPE_PREDS = ("is_signed", "is_unsigned", "is_integral", "is_floating_point", "is_numeric", "is_half_float",
                   "is_float8")

    def dtype_code(self, name: str) -> Optional[int]:
        return next((k for k, r in enumerate(self.DTYPE_TABLE) if r[0] == name), None)

    def has_dtor(self, t: RType) -> bool:
        """A struct whose destruction runs code: an explicit `__deinit__`, or a field (transitively) with one."""
        if t.kind != "struct" or t.name not in self.structs:
            return False
        info = self.structs[t.name]
        if any(m.name in ("__deinit__", "__del__") for m in info.decl.methods):
            return True
        return any(self.has_dtor(ft) for _, ft in info.fields)

    raw_used = False  # an untracked pointer type or value was seen

    @property
    def raw_hooks(self) -> bool:
        if not (self.memory_imported or self.raw_used) and {"MutUntrackedOrigin", "ImmutUntrackedOrigin"} \
                & self.program_names():
            self.raw_used = True  # (untracked pointers need no import: the prelude has Pointer and the origins)
        return self.memory_imported or self.raw_used

    def raw_of(self, et: RType, mut: bool = True) -> RType:
        self.raw_used = True
        return RType("raw", "mut" if mut else "imm", (et,))

    @staticmethod
    def ptr_of(et: RType, mut: bool, key: str) -> RType:
        return RType("ptr", f"{'mut' if mut else 'imm'}|{key}", (et,))

    @staticmethod
    def ptr_parts(t: RType) -> tuple[bool, str]:
        m, key = t.name.split("|", 1)
        return m == "mut", key

    def region_of(self, t: RType, ctx: Ctx, sp: Span) -> Var:
        _, key = self.ptr_parts(t)
        if key in ctx.freed:
            raise err(sp, f"use of a pointer into `{key}` after dealloc (undefined behavior)")
        v = ctx.lookup(key)
        if v is None:
            raise err(sp, "a pointer whose allocation is not in scope")
        return v

    def region_code(self, v: Var, ctx: Ctx) -> str:
        """The region's exec code, or its spec view (`Seq<Option<T>>`) honoring old()/final() for `mut` params."""
        if not ctx.in_spec:
            return v.rust
        if v.conv == "mut" and ctx.spec_clause == "ensures":
            return f"final({v.rust})@"
        if v.conv == "mut" and ctx.spec_clause == "ensures_old":
            return f"old({v.rust})@"
        return f"{v.rust}@"

    def ptr_expr(self, e: A.Expr, ctx: Ctx) -> tuple[str, RType, Var]:
        code, t = self.expr(e, ctx)
        if t.kind != "ptr":
            raise err(e.span, f"expected a pointer, got {t}")
        return code, t, self.region_of(t, ctx, e.span)

    def ptr_offset(self, base: str, rv: Var, k: Optional[A.Expr], ctx: Ctx, sp: Span) -> str:
        if k is None:
            return base
        kc, kt = self.expr(k, ctx, want=INT)
        if ctx.in_spec:
            return f"({base} + {kc})"
        if kt != INT:
            raise err(sp, "pointer offsets are Int")
        return f"({base} + {kc})"

    def ptr_base_k(self, p: A.Expr, k: Optional[A.Expr], ctx: Ctx) -> tuple[str, str, RType, Var]:
        """An address as (base pointer, offset): `p.unsafe_offset(i)[]` is (p, i), `p[unsafe_offset=k]` is (p, k)."""
        if k is None and isinstance(p, A.Call) and isinstance(p.func, A.Attribute) \
                and p.func.attr == "unsafe_offset" and len(p.args) == 1:
            inner = self.peek_type(p.func.value, ctx)
            if inner is not None and inner.kind == "ptr":
                p, k = p.func.value, p.args[0]
        base, pt, rv = self.ptr_expr(p, ctx)
        if not ctx.in_spec and not self.is_copy_type(pt.args[0]) and pt.args[0] != STRING:
            # the region model reads and writes trivially copyable elements only (no destructors, no moves out)
            raise err(p.span, f"reading or writing {pt.args[0]} elements through a pointer")
        if k is None:
            kc = "0int" if ctx.in_spec else "0i64"
        else:
            kc, kt = self.expr(k, ctx, want=INT)
            if not ctx.in_spec and kt != INT:
                raise err(k.span, "pointer offsets are Int")
        return base, kc, pt, rv

    def ptr_read(self, e: A.Subscript, ctx: Ctx) -> tuple[str, RType]:
        if e.index and e.kw != "unsafe_offset":
            raise err(e.span, "pointer access is `p[]` or `p[unsafe_offset=i]`")
        base, kc, pt, rv = self.ptr_base_k(e.value, e.index[0] if e.index else None, ctx)
        et = pt.args[0]
        if ctx.in_spec:
            code = f"ptr_get({self.region_code(rv, ctx)}, {base}, {kc})"
            if et == STRING:
                return f"{code}@", SSTR
            return (f"({code} as int)", SPECINT) if et.is_int else (code, et)
        # Mojo: an out-of-bounds or uninitialized read is undefined; the region requires neither happens
        if et == STRING:
            return f"{rv.rust}.read_str({base}, {kc})", et  # a copy of the String
        return f"{rv.rust}.read({base}, {kc})", et

    def ptr_write(self, target: A.Subscript, value: A.Expr, ctx: Ctx, sp: Span) -> None:
        if target.index and target.kw != "unsafe_offset":
            raise err(sp, "pointer access is `p[]` or `p[unsafe_offset=i]`")
        self.emit_ptr_write(target.value, target.index[0] if target.index else None, value, ctx, sp)

    def emit_ptr_write(self, p: A.Expr, k: Optional[A.Expr], value: A.Expr, ctx: Ctx, sp: Span,
                       init: bool = False) -> None:
        """`p[] = v` (`init` False: for a String, the slot must hold a value, which is destroyed) or
        `p.unsafe_write(v)` (`init` True: the slot is initialized, whatever it held)."""
        base, kc, pt, rv = self.ptr_base_k(p, k, ctx)
        mut, _ = self.ptr_parts(pt)
        if not mut or rv.conv == "read":
            raise err(sp, "writing through an immutable pointer")
        code, vt = self.expr(value, ctx, want=pt.args[0], consume=pt.args[0] == STRING)
        if vt != pt.args[0]:
            raise err(sp, f"storing {vt} through a pointer to {pt.args[0]}")
        b, o, v = ctx.fresh("base"), ctx.fresh("off"), ctx.fresh("v")
        self.line(f"let {b}: i64 = {base};", sp)
        self.line(f"let {o}: i64 = {kc};", sp)
        self.line(f"let {v}: {vt.rust()} = {code};", sp)
        if vt == STRING:
            if not init:
                # Mojo destroys the old value: undefined unless the slot holds one
                self.line(f"proof {{ assert(0 <= {b} + {o} < {rv.rust}@.len() && ptr_is_init({rv.rust}@, {b} as int, "
                          f"{o} as int)); }}", sp)
            self.line(f"{rv.rust}.write_str({b}, {o}, {v});", sp)
            return
        self.line(f"{rv.rust}.write({b}, {o}, {v});", sp)

    # ---- untracked memory (`raw`): run-time heap cells, every operation an unprovable obligation

    def raw_adopt(self, e: A.Expr, code: str, t: RType, ctx: Ctx) -> str:
        """A region (`alloc(...)`) becomes untracked memory: its cells move to the heap."""
        root = e.func.value if isinstance(e, A.Call) and isinstance(e.func, A.Attribute) and \
            e.func.attr in ("unsafe_leak", "into_thin") else e
        if isinstance(root, A.Transfer):
            root = root.value
        if isinstance(root, A.Name):
            v = ctx.lookup(root.id)
            if v is None or v.type.kind != "region" or v.conv != "local":
                raise err(e.span, "untracked memory from an allocation that is not a local variable")
            if root.id in ctx.freed:
                raise err(e.span, f"`{root.id}` was deallocated")
            ctx.freed.add(root.id)  # (its pointers are no longer valid in the region model)
            code = v.rust
        return f"m2v_raw_adopt::<{t.args[0].rust()}>({code}, {self.heap(t.args[0], True, ctx)})"

    def function_bitcasts(self, ctx: Ctx) -> bool:
        d = ctx.sig.decl if ctx.sig is not None else None
        if d is None:
            return False
        key = id(d)
        if key not in self.bitcast_fns:
            found: list[bool] = []
            A.transform(d.body, lambda x: found.append(True) if isinstance(x, A.Attribute)
                        and x.attr == "unsafe_bitcast" else None)
            self.bitcast_fns[key] = bool(found)
        return self.bitcast_fns[key]

    # ---- function values (defunctionalized)

    @staticmethod
    def mutates_name(name: str, body: list[A.Stmt]) -> bool:
        """Whether `body` may change `name`: an assignment rooted at it, or any method call or argument use of it."""
        found: list[bool] = []

        def root(x: A.Expr) -> Optional[str]:
            while isinstance(x, (A.Attribute, A.Subscript)):
                x = x.value
            return x.id if isinstance(x, A.Name) else None

        def fe(x: A.Expr):
            if isinstance(x, A.Call) and isinstance(x.func, A.Attribute) and root(x.func.value) == name:
                found.append(True)
            return None

        def fs(st):
            if isinstance(st, (A.Assign, A.AugAssign)) and root(st.target) == name:
                found.append(True)
            return None
        A.transform(body, fe, fs)
        return bool(found)

    @staticmethod
    def reassigned(name: str, ctx: Ctx) -> bool:
        """Whether the current function assigns `name` (`name = ...`) somewhere."""
        d = ctx.sig.decl if ctx.sig is not None else None
        found: list[bool] = []

        def fs(st):
            if isinstance(st, A.Assign) and isinstance(st.target, A.Name) and st.target.id == name:
                found.append(True)
            return None
        if d is not None:
            A.transform(d.body, lambda x: None, fs)
        return bool(found)

    def thin_type(self, t: A.TypeRef, spec_fn: bool) -> RType:
        if spec_fn:
            raise err(t.span, "a function value in a specification")
        if not t.thin:
            raise err(t.span, "a capturing function type as a value (only `thin` function values are modeled)")
        ps = [list_of(self.resolve_type(a.args[0])) if a.name == "*" and a.args else self.resolve_type(a)
              for a in t.args]  # (`*args: Int`: the arguments as a List, the last parameter)
        if any(not self.is_copy_type(p) and not (p.kind == "list" and i == len(t.args) - 1 and t.args[i].name == "*")
               for i, p in enumerate(ps)):
            raise err(t.span, "a function value whose parameters are not trivially copyable")
        ret = self.resolve_type(t.ret) if t.ret is not None else UNIT
        et = (self.resolve_type(t.raises_type) if t.raises_type is not None else ERROR) if t.raises else None
        key = re.sub(r"[^0-9A-Za-z]+", "_", "_".join(p.rust() for p in ps) + "__" + ret.rust()
                     + ("__r" + et.rust() if et else "")).strip("_")
        self.thin_fns.setdefault(key, (ps, ret, et))
        self.thin_variants.setdefault(key, [])
        return RType("thinfn", key)

    def thin_value(self, e: A.Expr, want: RType, ctx: Ctx) -> Optional[tuple[str, RType]]:
        """A lambda or a function name where a function value is expected: its variant of the enum."""
        fr: Optional[FnRef] = None
        if isinstance(e, A.Lambda):
            fr = self.lambda_ref(e, ctx)
        elif isinstance(e, A.Name):
            v = ctx.lookup(e.id)
            if v is not None and v.conv == "fnref":
                fr = v.fnref
            elif v is None and len(self.fns.get(e.id, [])) == 1:
                g = self.fns[e.id][0]
                fr = FnRef(g, [], g.rust)
        if fr is None:
            return None
        if fr.caps:
            raise err(e.span, "a capturing closure as a function value (thin function values capture nothing)")
        ps, ret, et = self.thin_fns[want.name]
        sig = fr.sig
        if [p.type for p in sig.params] != ps or sig.ret != ret or sig.err != et \
                or any(p.conv not in ("read", "var") for p in sig.params) or sig.out_param:
            raise err(e.span, f"a function of another type where `{want}` is expected")
        vs = self.thin_variants[want.name]
        if sig.rust not in vs:
            vs.append(sig.rust)
        return f"M2vFn_{want.name}::F{vs.index(sig.rust)}", want

    def thin_call(self, fcode: str, ft: RType, e: A.Call, ctx: Ctx) -> tuple[str, RType]:
        ps, ret, et = self.thin_fns[ft.name]
        args = list(e.args)
        if ps and ps[-1].kind == "list" and not self.is_copy_type(ps[-1]):
            # a variadic last parameter: the remaining arguments as a List
            args = args[:len(ps) - 1] + [A.ListLit(e.span, args[len(ps) - 1:])]
        if e.kwargs or len(args) != len(ps):
            raise err(e.span, f"a call of a function value takes {len(ps)} positional arguments")
        f = ctx.fresh("fv")
        ctx.pre.append((f"let {f}: {ft.rust()} = {fcode};", e.span))
        codes = []
        for a, pt in zip(args, ps):
            a = self.float_literal_for(a, pt)
            c, t = self.expr(a, ctx, want=pt)
            if t != pt:
                raise err(a.span, f"argument {t} where {pt} is expected")
            codes.append(c)
        call = f"m2v_fncall_{ft.name}({', '.join([f] + codes + self.heap_args(f'::m2v_fncall_{ft.name}', ctx))})"
        if et is not None:
            return self.raising_call(call, PreludeRaise("a function value", et), ctx, e.span), ret
        return call, ret

    def emit_thin_fns(self) -> None:
        for key, (ps, ret, et) in self.thin_fns.items():
            vs = self.thin_variants[key]
            self.line("#[derive(Clone, Copy, PartialEq, Eq)]")
            self.line(f"pub enum M2vFn_{key} {{ {', '.join(f'F{i}' for i in range(len(vs)))} }}")
            args = ", ".join(f"a{i}: {p.rust()}" for i, p in enumerate(ps))
            rt = ret.rust() if et is None else f"Result<{ret.rust()}, {et.rust()}>"
            call_args = ", ".join(f"a{i}" if self.is_copy_type(p) else f"&a{i}" for i, p in enumerate(ps))
            # verified dispatch: a call through the value requires the precondition of the function it holds and
            # ensures that function's postcondition (Verus's `call_requires` / `call_ensures` of the function item)
            tup = f"({call_args},)" if ps else "()"
            dkey = f"::m2v_fncall_{key}"
            hctx = Ctx(None, "exec")
            hctx.hkey = dkey
            hargs = {r: self.heap_args(f"::{r}", hctx) for r in vs}  # (edges to the variants, for the effects)
            hps = self.heap_params(dkey)
            self.line(f"pub fn m2v_fncall_{key}(f: M2vFn_{key}{', ' if args else ''}{args}"
                      f"{''.join(', ' + h for h in hps)}) -> (m2v_r: {rt})")
            if vs and not hps:
                self.line("    requires match f { " + " ".join(f"M2vFn_{key}::F{i} => call_requires({r}, {tup}),"
                                                         for i, r in enumerate(vs)) + " },")
                self.line("    ensures match f { " + " ".join(f"M2vFn_{key}::F{i} => call_ensures({r}, {tup}, m2v_r),"
                                                        for i, r in enumerate(vs)) + " },")
            self.line("{")
            arms = " ".join(f"M2vFn_{key}::F{i} => {r}({', '.join(x for x in [call_args] + hargs[r] if x)}),"
                            for i, r in enumerate(vs))
            self.line(f"    match f {{ {arms} }}")
            self.line("}")

    def fn_name_query(self, e: A.Call, ctx: Ctx) -> Optional[str]:
        """`get_function_name[f]()` (the source name) and `get_linkage_name[f]()` (`module::f(::SIMD[DType.int, 1])`,
        observed for parameters of scalar types; others are rejected)."""
        f = e.func
        if not (isinstance(f, A.Name) and f.id in self.fn_name_queries and ctx.lookup(f.id) is None
                and len(e.params) == 1 and not e.args and not e.kwargs and isinstance(e.params[0], A.Name)):
            return None
        fn = e.params[0].id
        if fn not in self.fns or len(self.fns[fn]) != 1 or ctx.lookup(fn) is not None:
            raise err(e.span, f"{f.id}[{fn}]: a function defined in the program, without overloads")
        if self.fn_name_queries[f.id] == "get_function_name":
            return fn
        sig = self.fns[fn][0]
        if any(not (p.type.is_int or p.type.kind == "float") for p in sig.params) or sig.decl.metaparams:
            raise err(e.span, f"get_linkage_name[{fn}]: Mojo's mangling of these parameter types is not modeled")
        stem = os.path.splitext(os.path.basename(e.span.file))[0]
        return f"{stem}::{fn}(" + ", ".join("::" + self.reflect_name(p.type, e.span) for p in sig.params) + ")"

    # ---- Dicts and Sets keyed by structs: run-time models (every operation requires `m2v_untracked()`)

    def key_eq_fn(self, k: RType, sp: Span) -> FnSig:
        """`m2v_keq_<S>(a, b) -> Bool: return a == b`, translated as Mojo code (the struct's `__eq__`, or Equatable's
        default field by field)."""
        if k.name in self.key_eqs:
            return self.key_eqs[k.name]
        info = self.structs[k.name]
        if not ({"Equatable", "Hashable"} <= set(info.traits) or "__eq__" in info.methods):
            raise err(sp, f"a Dict or Set key `{k}` that is not Equatable and Hashable")
        tr = A.TypeRef(k.name, [], sp)
        d = A.FuncDef(f"m2v_keq_{k.name}", [A.Param("a", "read", tr, None, sp), A.Param("b", "read", tr, None, sp)],
                      A.TypeRef("Bool", [], sp), False, None,
                      [A.Return(sp, A.Compare(sp, A.Name(sp, "a"), ["=="], [A.Name(sp, "b")]))], A.FuncSpecs(), [], sp)
        sig = self.signature(d)
        sig.rust = rname(d.name)
        self.key_eqs[k.name] = sig
        self.pending_fns.append(sig)
        return sig

    # ---- verified Dicts and Sets keyed by structs of integers and Bools

    def key_verifiable(self, k: RType) -> bool:
        """A key struct whose equality is the generated field-by-field one over integers and Bools (and nested
        such structs): its `==` is structural, and Mojo's default hash agrees with it, so an association list
        searched with that equality is Mojo's Dict/Set. Custom `__eq__`/`__hash__`, floats (`0.0 == -0.0` with
        different hashes) and Strings stay on the run-time model."""
        if k.kind != "struct" or k.name not in self.structs:
            return False
        info = self.structs[k.name]
        if any(m in info.methods for m in ("__eq__", "__ne__", "__hash__")) or info.decl.metaparams:
            return False
        return all(ft.is_int or ft == BOOL or self.key_verifiable(ft) for _, ft in info.fields) and bool(info.fields)

    def key_eq_rust(self, k: RType, out: list[str], done: set) -> tuple[str, str]:
        """(spec fn, exec fn) names of the structural equality of key struct `k`, emitted into `out` once."""
        n = rname(k.name)
        spec, ex = f"m2v_kqs_{n}", f"m2v_kq_{n}"
        if n in done:
            return spec, ex
        done.add(n)
        sp_parts, ex_parts = [], []
        for fname, ft in self.structs[k.name].fields:
            f_ = rname(fname)
            if ft.kind == "struct":
                s2, e2 = self.key_eq_rust(ft, out, done)
                sp_parts.append(f"{s2}(a.{f_}, b.{f_})")
                ex_parts.append(f"{e2}(&a.{f_}, &b.{f_})")
            else:
                sp_parts.append(f"a.{f_} == b.{f_}")
                ex_parts.append(f"a.{f_} == b.{f_}")
        kr = k.rust()
        out.append(f"pub open spec fn {spec}(a: {kr}, b: {kr}) -> bool {{ {' && '.join(sp_parts)} }}")
        out.append(f"pub fn {ex}(a: &{kr}, b: &{kr}) -> (r: bool) ensures r == {spec}(*a, *b) "
                   f"{{ {' && '.join(ex_parts)} }}")
        return spec, ex

    def keyed_verified(self, kt: RType) -> bool:
        return self.key_verifiable(kt.args[0]) and (kt.kind == "kset" or self.is_copy_type(kt.args[1]))

    KEYED_VERIFIED = r"""
pub struct NAME { pub items: Vec<ITEM> }
impl NAME {
    pub open spec fn wf(&self) -> bool {
        forall|i: int, j: int| 0 <= i < j < self.items@.len() ==> !KQS(self.items@[i]KF, self.items@[j]KF)
    }
    pub open spec fn has(&self, k: K) -> bool {
        exists|i: int| 0 <= i < self.items@.len() && KQS(self.items@[i]KF, k)
    }
    pub open spec fn index_of(&self, k: K) -> int {
        choose|i: int| 0 <= i < self.items@.len() && KQS(self.items@[i]KF, k)
    }
    pub open spec fn size(&self) -> int { self.items@.len() as int }
    pub fn new() -> (r: Self) ensures r.wf(), r.size() == 0, forall|k: K| #[trigger] r.has(k) == false {
        NAME { items: Vec::new() }
    }
    fn find(&self, k: &K) -> (r: Option<usize>)
        requires self.wf(),
        ensures
            r matches Some(i) ==> i < self.items@.len() && KQS(self.items@[i as int]KF, *k) && self.index_of(*k) == i as int,
            r is None ==> !self.has(*k),
    {
        let mut i: usize = 0;
        while i < self.items.len()
            invariant self.wf(), i <= self.items@.len(),
                forall|j: int| 0 <= j < i ==> !KQS(#[trigger] self.items@[j]KF, *k),
            decreases self.items@.len() - i,
        {
            if KQ(&self.items[i]KF, k) {
                proof {
                    let c = self.index_of(*k);
                    assert(self.has(*k));
                    if c != i as int {
                        if c < i as int { assert(!KQS(self.items@[c]KF, *k)); }
                        else { assert(!KQS(self.items@[i as int]KF, self.items@[c]KF)); }
                    }
                }
                return Some(i);
            }
            i += 1;
        }
        None
    }
    pub fn contains(&self, k: &K) -> (r: bool) requires self.wf() ensures r == self.has(*k) {
        self.find(k).is_some()
    }
    pub fn len(&self) -> (r: i64) ensures r == self.size() { mojo_vec_len(&self.items) }
    pub fn PUT(&mut self, PUTARGS)
        requires old(self).wf(),
        ensures
            final(self).wf(), final(self).has(k), VALPOST
            forall|k2: K| #![trigger final(self).has(k2)] #![trigger old(self).has(k2)] !KQS(k2, k) ==> (final(self).has(k2) == old(self).has(k2)
                FRAMEVAL),
            final(self).size() == old(self).size() + if old(self).has(k) { 0int } else { 1int },
    {
        match self.find(&k) {
            Some(i) => {
                let ghost o = self.items@;
                SETAT
                proof {
                    let n = o.len() as int;
                    assert forall|a: int, b: int| 0 <= a < b < n implies !KQS(self.items@[a]KF, self.items@[b]KF) by {
                        if a == i as int { assert(!KQS(o[a]KF, o[b]KF)); }
                        else if b == i as int { assert(!KQS(o[a]KF, o[b]KF)); }
                        else { assert(self.items@[a] == o[a]); assert(self.items@[b] == o[b]); }
                    }
                    assert(KQS(self.items@[i as int]KF, k));
                    assert(self.has(k));
                    let d = self.index_of(k);
                    if d != i as int {
                        if d < i as int { assert(!KQS(self.items@[d]KF, self.items@[i as int]KF)); }
                        else { assert(!KQS(self.items@[i as int]KF, self.items@[d]KF)); }
                    }
                    assert forall|k2: K| #![trigger self.has(k2)] !KQS(k2, k) implies (self.has(k2) == old(self).has(k2) FRAMEVAL) by {
                        if old(self).has(k2) {
                            let c = old(self).index_of(k2);
                            assert(c != i as int);
                            assert(self.items@[c] == o[c]);
                            assert(KQS(self.items@[c]KF, k2));
                            let e = self.index_of(k2);
                            if e != c {
                                if e == i as int {} else if e < c { assert(!KQS(self.items@[e]KF, self.items@[c]KF)); }
                                else { assert(!KQS(self.items@[c]KF, self.items@[e]KF)); }
                            }
                        }
                        if self.has(k2) {
                            let e = self.index_of(k2);
                            assert(e != i as int);
                            assert(self.items@[e] == o[e]);
                            assert(KQS(o[e]KF, k2));
                        }
                    }
                }
            }
            None => {
                let ghost o = self.items@;
                self.items.push(NEWITEM);
                proof {
                    let n = o.len() as int;
                    assert forall|a: int, b: int| 0 <= a < b < n + 1 implies !KQS(self.items@[a]KF, self.items@[b]KF) by {
                        if b == n { assert(self.items@[a] == o[a]); assert(!KQS(o[a]KF, k)); }
                        else { assert(self.items@[a] == o[a]); assert(self.items@[b] == o[b]); }
                    }
                    assert(KQS(self.items@[n]KF, k));
                    assert(self.has(k));
                    let d = self.index_of(k);
                    if d != n { assert(self.items@[d] == o[d]); assert(!KQS(o[d]KF, k)); }
                    assert forall|k2: K| #![trigger self.has(k2)] !KQS(k2, k) implies (self.has(k2) == old(self).has(k2) FRAMEVAL) by {
                        if old(self).has(k2) {
                            let c = old(self).index_of(k2);
                            assert(self.items@[c] == o[c]);
                            assert(KQS(self.items@[c]KF, k2));
                            let e = self.index_of(k2);
                            if e != c {
                                if e == n {} else if e < c { assert(!KQS(self.items@[e]KF, self.items@[c]KF)); }
                                else { assert(!KQS(self.items@[c]KF, self.items@[e]KF)); }
                            }
                        }
                        if self.has(k2) {
                            let e = self.index_of(k2);
                            assert(e != n);
                            assert(self.items@[e] == o[e]);
                            assert(KQS(o[e]KF, k2));
                        }
                    }
                }
            }
        }
    }
DICTONLY
}
"""

    KEYED_DICT_EXTRA = r"""
    pub open spec fn lookup(&self, k: K) -> V { self.items@[self.index_of(k)].1 }
    pub fn get_opt(&self, k: &K) -> (r: Option<V>)
        requires self.wf(),
        ensures r is Some <==> self.has(*k), r matches Some(v) ==> v == self.lookup(*k),
    {
        match self.find(k) { Some(i) => Some(self.items[i].1), None => None }
    }
"""

    def emit_keyed_verified(self, name: str, kt: RType, eqs: list[str], done: set) -> None:
        k = kt.args[0]
        kqs, kq = self.key_eq_rust(k, eqs, done)
        dict_ = kt.kind == "kdict"
        rep = {"NAME": name, "K": k.rust(), "KQS": kqs, "KQ": kq}
        if dict_:
            rep.update({"ITEM": f"({k.rust()}, {kt.args[1].rust()})", "KF": ".0", "PUT": "set",
                        "PUTARGS": f"k: {k.rust()}, v: {kt.args[1].rust()}",
                        "VALPOST": "final(self).lookup(k) == v,",
                        "FRAMEVAL": "&& (old(self).has(k2) ==> final(self).lookup(k2) == old(self).lookup(k2))",
                        "SETAT": "self.items.set(i, (k, v));", "NEWITEM": "(k, v)",
                        "DICTONLY": re.sub(r"\bV\b", kt.args[1].rust(), re.sub(r"\bK\b", k.rust(), self.KEYED_DICT_EXTRA))})
        else:
            rep.update({"ITEM": k.rust(), "KF": "", "PUT": "add", "PUTARGS": f"k: {k.rust()}", "VALPOST": "",
                        "FRAMEVAL": "", "SETAT": "let _ = k;", "NEWITEM": "k", "DICTONLY": ""})
        text = self.KEYED_VERIFIED
        # longest placeholders first (`KQS` before `KQ` before `K`)
        for ph in sorted(rep, key=len, reverse=True):
            text = re.sub(rf"\b{ph}\b", rep[ph], text)
        text = text.replace("FRAMEVAL", "")
        for ln in text.strip("\n").split("\n"):
            self.line(ln)

    def emit_keyed(self) -> None:
        eqs: list[str] = []
        done: set = set()
        for name, kt in self.keyed_types.items():
            if self.keyed_verified(kt):
                self.emit_keyed_verified(name, kt, eqs, done)
        for ln in eqs:
            self.line(ln)
        for name, kt in self.keyed_types.items():
            if self.keyed_verified(kt):
                continue
            k = kt.args[0]
            eq = self.key_eqs[k.name].rust
            by_ref = not self.is_copy_type(k)
            ref = "&" if by_ref else ""
            kr = k.rust()
            cmp = lambda a, b: f"{eq}({ref}{a}, {ref}{b})" if by_ref else f"{eq}({a}, {b})"  # noqa: E731
            self.line("#[verifier::external_body]")
            if kt.kind == "kdict":
                vt = kt.args[1]
                vr = vt.rust()
                self.line(f"pub struct {name} {{ pub items: std::vec::Vec<({kr}, {vr})> }}")
                self.line(f"impl {name} {{")
                body = [
                    f"pub fn new() -> (r: Self) requires m2v_untracked() {{ {name} {{ items: std::vec::Vec::new() }} }}",
                    f"pub fn set(&mut self, k: {kr}, v: {vr}) requires m2v_untracked() {{ for it in self.items.iter_mut() "
                    f"{{ if {cmp('it.0', 'k').replace('&it.0', '&it.0')} {{ it.1 = v; return; }} }} self.items.push((k, v)); }}",
                    f"pub fn get(&self, k: &{kr}) -> (r: {vr}) requires m2v_untracked() {{ for it in self.items.iter() "
                    f"{{ if {eq}({'&it.0, k' if by_ref else 'it.0, *k'}) {{ return {self.copy_expr(vt, 'it.1')}; }} }} "
                    f"mojo_opaque_unrun(\"a Dict lookup of a missing key (Mojo raises KeyError)\"); unreachable!() }}",
                    f"pub fn contains(&self, k: &{kr}) -> (r: bool) requires m2v_untracked() {{ self.items.iter().any(|it| "
                    f"{eq}({'&it.0, k' if by_ref else 'it.0, *k'})) }}",
                    "pub fn len(&self) -> (r: i64) requires m2v_untracked() { self.items.len() as i64 }",
                ]
            else:
                self.line(f"pub struct {name} {{ pub items: std::vec::Vec<{kr}> }}")
                self.line(f"impl {name} {{")
                body = [
                    f"pub fn new() -> (r: Self) requires m2v_untracked() {{ {name} {{ items: std::vec::Vec::new() }} }}",
                    f"pub fn add(&mut self, k: {kr}) requires m2v_untracked() {{ if !self.items.iter().any(|it| "
                    f"{eq}({'it, &k' if by_ref else '*it, k'})) {{ self.items.push(k); }} }}",
                    f"pub fn contains(&self, k: &{kr}) -> (r: bool) requires m2v_untracked() {{ self.items.iter().any(|it| "
                    f"{eq}({'it, k' if by_ref else '*it, *k'})) }}",
                    "pub fn len(&self) -> (r: i64) requires m2v_untracked() { self.items.len() as i64 }",
                ]
            for b in body:
                self.line("    #[verifier::external_body]")
                self.line("    " + b)
            self.line("}")

    def keyed_arg(self, x: A.Expr, kt: RType, ctx: Ctx) -> str:
        """A key argument by reference (`&k`) for lookups."""
        c, t = self.expr(x, ctx, want=kt.args[0])
        if t != kt.args[0]:
            raise err(x.span, f"a key {t} where {kt.args[0]} is expected")
        if self.is_copy_type(t):
            return f"&{c}"
        v = ctx.lookup(x.id) if isinstance(x, A.Name) else None
        return c if v is not None and v.conv == "read" else f"&{c}"

    def is_host_target(self, e: A.Expr, ctx: Ctx) -> bool:
        """`CompilationTarget.current()`, or a local `comptime host = CompilationTarget.current()`."""
        if isinstance(e, A.Name) and ctx.lookup(e.id) is None and e.id in self.target_names:
            return True
        return isinstance(e, A.Call) and isinstance(e.func, A.Attribute) and e.func.attr == "current" \
            and isinstance(e.func.value, A.Name) and e.func.value.id == "CompilationTarget" and not e.args

    def raw_pure(self, e: A.Expr) -> bool:
        """An untracked-pointer expression that may be evaluated twice: a place, or `unsafe_ptr()` and the other
        identity methods on one (for `p[] += v`)."""
        if isinstance(e, A.Call) and isinstance(e.func, A.Attribute) and not e.kwargs \
                and e.func.attr in ("unsafe_ptr", "unsafe_origin_cast", "unsafe_span") and not e.args:
            return self.raw_pure(e.func.value)
        return self._is_place(e)

    @staticmethod
    def raw_base(pt: RType) -> RType:
        """The element type of the heap a raw pointer's block lives in (a bitcast view: its byte block)."""
        return pt.args[1] if len(pt.args) == 2 else pt.args[0]

    def heap_spec(self, et: RType, ctx: Ctx, sp: Span) -> str:
        """The ghost heap of `et` as a specification sees it here: the entry state in @requires, `old`/`final` in
        @ensures of a function that changes it, the current state in body proofs."""
        tk = self.heap_tkey(et.rust())
        n = f"m2v_heap_{tk}"
        key = self.cur_key(ctx)
        eff = self.heap_effects.get(key or "", {}).get(tk)
        if tk in ctx.heap_owned:
            return n
        if self.heap_effects and eff is None:
            raise err(sp, f"a specification about untracked memory of {et} in a function that does not use it")
        if eff is not None and eff[1]:
            if ctx.spec_clause == "ensures":
                return f"final({n})"
            if ctx.spec_clause == "ensures_old":
                return f"old({n})"
        return n

    def raw_spec_value(self, e: A.Subscript, ctx: Ctx) -> tuple[str, RType]:
        """`p[]` / `p[unsafe_offset=k]` in a specification: the value held (its view for Lists and Strings)."""
        pt = self.peek_type(e.value, ctx) or UNIT
        pc, _ = self.expr(e.value, ctx)
        kc = self.spec_coerce(e.index[0], ctx, SPECINT) if e.index else "0int"
        view = self.raw_view(pt)
        h = self.heap_spec(self.raw_base(pt), ctx, e.span)
        if view is not None:
            vt, nb = view
            return f"m2v_le_get({h}.blocks[{pc}.blk], {pc}.off + ({kc}) * {nb}, {nb}nat)", SPECINT
        et = pt.args[0]
        code = f"{h}.val({pc}, {kc})"
        if et.is_int:
            return f"({code} as int)", SPECINT
        if et == STRING:
            return f"{code}@", SSTR
        if et.kind == "list":
            return f"{code}@", seq_of(et.args[0])
        return code, et

    def is_raw_deref(self, e: A.Expr, ctx: Ctx) -> bool:
        # (`p[k]` without the keyword is the translator's own form, from `ref` results through untracked memory)
        return isinstance(e, A.Subscript) and (not e.index or e.kw == "unsafe_offset" or (e.kw is None and len(e.index) == 1)) \
            and (self.peek_type(e.value, ctx) or UNIT).kind == "raw"

    def raw_cell(self, e: A.Subscript, ctx: Ctx) -> tuple[str, str, RType]:
        """`p[]` / `p[unsafe_offset=k]` of an untracked pointer: (pointer code, offset code, element type)."""
        if ctx.in_spec:
            raise err(e.span, "untracked memory in a specification")
        pc, pt = self.expr(e.value, ctx)
        if e.index:
            kc, kt = self.expr(e.index[0], ctx, want=INT)
            if kt != INT:
                raise err(e.span, "pointer offsets are Int")
        else:
            kc = "0i64"
        p, k = ctx.fresh("rp"), ctx.fresh("rk")
        ctx.pre.append((f"let {p}: MRaw = {pc};", e.span))
        ctx.pre.append((f"let {k}: i64 = {kc};", e.span))
        return p, k, pt.args[0]

    def raw_read(self, e: A.Subscript, ctx: Ctx) -> tuple[str, RType]:
        view = self.raw_view(self.peek_type(e.value, ctx) or UNIT)
        if view is not None:
            p, k, vt = self.raw_cell(e, ctx)
            return (f"(m2v_raw_rd_le({p}, {k} * {view[1]}i64, {view[1]}i64, {self.heap(BYTE, False, ctx)}) "
                    f"as {vt.rust()})"), vt  # little-endian
        p, k, et = self.raw_cell(e, ctx)
        if self.is_copy_type(et):
            return f"m2v_raw_read::<{et.rust()}>({p}, {k}, {self.heap(et, False, ctx)})", et  # a copy
        if et == STRING:
            return f"m2v_raw_get_str({p}, {k}, {self.heap(et, False, ctx)})", et
        if et.kind == "list" and self.is_copy_type(et.args[0]):
            return f"m2v_raw_get_vec::<{et.args[0].rust()}>({p}, {k}, {self.heap(et, False, ctx)})", et
        if et.kind == "list" and et.args[0] == STRING:
            return f"m2v_raw_get_strs({p}, {k}, {self.heap(et, False, ctx)})", et
        if et.kind in ("list", "string") and all(a.kind == "string" or self.is_copy_type(a) for a in et.args):
            return f"m2v_raw_get::<{et.rust()}>({p}, {k}, {self.heap(et, False, ctx)})", et
        t, c = ctx.fresh("rt"), ctx.fresh("rc")
        copy = self.copy_expr(et, t)
        hp = self.heap(et, True, ctx)
        return (f"{{ let {t}: {et.rust()} = m2v_raw_take::<{et.rust()}>({p}, {k}, {hp}); let {c}: {et.rust()} = {copy}; "
                f"m2v_raw_put::<{et.rust()}>({p}, {k}, {t}, {hp}); {c} }}"), et

    def raw_assign(self, target: A.Expr, value: A.Expr, ctx: Ctx, sp: Span) -> None:
        """`p[] = v`, or `p[].a.b = v` (the value is taken out, updated and put back)."""
        root, path = target, []
        while isinstance(root, A.Attribute):
            path.append(root.attr)
            root = root.value
        assert isinstance(root, A.Subscript)
        mut = (self.peek_type(root.value, ctx) or UNIT).name in ("mut", "mutspan")
        if not mut:
            raise err(sp, "writing through an immutable pointer")
        view = self.raw_view(self.peek_type(root.value, ctx) or UNIT)
        if view is not None:
            if path:
                raise err(sp, "fields through a bitcast pointer")
            p, k, et = self.raw_cell(root, ctx)
            vc, vt = self.expr(value, ctx, want=et)
            if vt != et:
                raise err(sp, f"storing {vt} through a pointer to {et}")
            self.line(f"m2v_raw_wr_le({p}, {k} * {view[1]}i64, {view[1]}i64, ({vc}) as u64, {self.heap(BYTE, True, ctx)});", sp)
            return
        if not path:
            p, k, et = self.raw_cell(root, ctx)
            vc, vt = self.expr(value, ctx, want=et, consume=True)
            if vt != et:
                raise err(sp, f"storing {vt} through a pointer to {et}")
            v = ctx.fresh("rv")
            self.line(f"let {v}: {et.rust()} = {vc};", sp)
            self.line(f"m2v_raw_assign::<{et.rust()}>({p}, {k}, {v}, {self.heap(et, True, ctx)});", sp)
            return
        # the value first (it may read the same cell: `p[].s += "!"`), then the cell is taken, updated, put back
        ft = (self.peek_type(root.value, ctx) or UNIT).args[0]
        for a in reversed(path):
            if ft.kind != "struct" or a not in dict(self.structs[ft.name].fields):
                raise err(sp, f"`.{a}` of {ft} through an untracked pointer")
            ft = dict(self.structs[ft.name].fields)[a]
        vc_, vt_ = self.expr(value, ctx, want=ft, consume=True)
        if vt_ != ft:
            raise err(sp, f"storing {vt_} in a field of type {ft}")
        vv = ctx.fresh("rv")
        self.line(f"let {vv}: {ft.rust()} = {vc_};", sp)
        p, k, et = self.raw_cell(root, ctx)
        tmp = ctx.fresh("rs")
        self.line(f"let mut {tmp}: {et.rust()} = m2v_raw_take::<{et.rust()}>({p}, {k}, {self.heap(et, True, ctx)});", sp)
        ctx.scopes.append({tmp: Var(tmp, et, "local"), vv: Var(vv, ft, "local")})
        try:
            t2: A.Expr = A.Name(sp, tmp)
            for a in reversed(path):
                t2 = A.Attribute(sp, t2, a)
            self.assign(t2, A.Transfer(sp, A.Name(sp, vv)) if not self.is_copy_type(ft) else A.Name(sp, vv), ctx, sp)
        finally:
            ctx.scopes.pop()
        self.line(f"m2v_raw_put::<{et.rust()}>({p}, {k}, {tmp}, {self.heap(et, True, ctx)});", sp)

    def raw_method_call(self, f: A.Attribute, e: A.Call, ctx: Ctx, want: Optional[RType]) -> tuple[str, RType]:
        """`p[].m(args)`: the value is taken out, the method called on it, and the value put back."""
        root = f.value
        assert isinstance(root, A.Subscript)
        p, k, et = self.raw_cell(root, ctx)
        tmp = ctx.fresh("rs")
        # (the method may raise between the take and the put: the cell can be left uninitialized)
        ctx.pre.append((f"let mut {tmp}: {et.rust()} = m2v_raw_take::<{et.rust()}>({p}, {k}, {self.heap(et, True, ctx, kill=True)});",
                        e.span))
        ctx.scopes.append({tmp: Var(tmp, et, "local")})
        try:
            code, rt = self.call(replace(e, func=A.Attribute(f.span, A.Name(f.span, tmp), f.attr)), ctx, want)
        finally:
            ctx.scopes.pop()
        r = ctx.fresh("rr")
        ctx.pre.append((f"let {r}: {rt.rust()} = {code};", e.span))
        ctx.pre.append((f"m2v_raw_put::<{et.rust()}>({p}, {k}, {tmp}, {self.heap(et, True, ctx)});", e.span))
        return r, rt

    @staticmethod
    def raw_view(pt: RType) -> Optional[tuple[RType, int]]:
        """A bitcast view (`raw` with args (U, UInt8)): U and its size in bytes; None for a plain pointer."""
        if len(pt.args) == 2:
            return pt.args[0], pt.args[0].int_info.bits // 8
        return None

    def raw_method(self, f: A.Attribute, e: A.Call, pt: RType, ctx: Ctx) -> tuple[str, RType]:
        sp = e.span
        if ctx.in_spec:
            raise err(sp, "untracked memory in a specification")
        a = f.attr
        et = pt.args[0]
        code, _ = self.expr(f.value.value if isinstance(f.value, A.Transfer) else f.value, ctx)
        view = self.raw_view(pt)
        base = pt.args[1] if view else et
        if a == "unsafe_bitcast" and len(e.params) == 1 and not e.args and not e.kwargs:
            ut = self.resolve_type(self.type_from_expr(e.params[0]))
            if ut == base:
                return code, RType("raw", pt.name, (base,))  # back to the cells' own type
            if base != BYTE or not ut.is_int or ut.int_info.bits not in (8, 16, 32, 64):
                raise err(sp, f"unsafe_bitcast[{ut}] of a pointer to {base} (integer views of byte memory are modeled)")
            return code, RType("raw", pt.name, (ut, base))
        if view is not None:
            vt, n = view
            if a == "unsafe_offset" and len(e.args) == 1 and not e.kwargs:
                kc, kt = self.expr(e.args[0], ctx, want=INT)
                if kt != INT:
                    raise err(sp, "pointer offsets are Int")
                return f"m2v_raw_offset({code}, ({kc}) * {n}i64)", pt
            if a in ("unsafe_write", "init_pointee_move", "init_pointee_copy") and len(e.args) == 1:
                if pt.name != "mut":
                    raise err(sp, "writing through an immutable pointer")
                p = ctx.fresh("rp")
                ctx.pre.append((f"let {p}: MRaw = {code};", sp))
                vc, vt2 = self.expr(e.args[0], ctx, want=vt)
                if vt2 != vt:
                    raise err(sp, f"storing {vt2} through a pointer to {vt}")
                return f"m2v_raw_wr_le({p}, 0i64, {n}i64, ({vc}) as u64, {self.heap(BYTE, True, ctx)})", UNIT
            raise err(sp, f"pointer.{a} of a bitcast pointer is not modeled")
        if a == "unsafe_span" and not e.args and not e.kwargs and not pt.name.endswith("span"):
            # `allocation.unsafe_span()`: the cells from the pointer to the end of its block
            return code, RType("raw", "mutspan" if pt.name == "mut" else "immspan", pt.args)
        if a == "fill" and len(e.args) == 1 and not e.kwargs and pt.name.endswith("span"):
            if pt.name != "mutspan":
                raise err(sp, "writing through an immutable span")
            if not self.is_copy_type(et) or not et.is_int:
                raise err(sp, "fill of an untracked span of non-integer elements")
            p = ctx.fresh("rp")
            ctx.pre.append((f"let {p}: MRaw = {code};", sp))
            vc, vt = self.expr(e.args[0], ctx, want=et)
            if vt != et:
                raise err(sp, f"filling a span of {et} with {vt}")
            return f"m2v_raw_fill::<{et.rust()}>({p}, {vc}, {self.heap(et, True, ctx)})", UNIT
        if pt.name.endswith("span"):
            raise err(sp, f"untracked span.{a} is not modeled")
        if a in ("unsafe_ptr", "unsafe_origin_cast", "unsafe_with_layout", "into_thin", "unsafe_mut_cast") \
                or (a == "copy" and not e.args):
            return code, pt  # the same untracked memory
        if a == "unsafe_offset" and len(e.args) == 1 and not e.kwargs:
            kc, kt = self.expr(e.args[0], ctx, want=INT)
            if kt != INT:
                raise err(sp, "pointer offsets are Int")
            return f"m2v_raw_offset({code}, {kc})", pt
        if a == "unsafe_store" and len(e.args) == 1 and all(
                isinstance(x, A.KwArg) and x.name == "volatile" for x in e.params):
            a = "unsafe_write"  # a scalar store (volatile only orders it for devices: the same store here)
        if a in ("unsafe_write", "init_pointee_move", "init_pointee_copy") and len(e.args) == 1:
            if pt.name != "mut":
                raise err(sp, "writing through an immutable pointer")
            p = ctx.fresh("rp")
            ctx.pre.append((f"let {p}: MRaw = {code};", sp))
            vc, vt = self.expr(e.args[0], ctx, want=et, consume=a != "init_pointee_copy")
            if vt != et:
                raise err(sp, f"storing {vt} through a pointer to {et}")
            if a == "init_pointee_copy" and not self.is_copy_type(et):
                vc = self.copy_expr(et, vc)
            return f"m2v_raw_init::<{et.rust()}>({p}, 0i64, {vc}, {self.heap(et, True, ctx)})", UNIT
        if a == "unsafe_write" and not e.args and len(e.kwargs) == 1 and e.kwargs[0][0] == "copy":
            return self.raw_method(f, replace(e, args=[e.kwargs[0][1]], kwargs=[]), pt, ctx) \
                if self.is_copy_type(et) else self.raw_method(
                    replace(f, attr="init_pointee_copy"), replace(e, args=[e.kwargs[0][1]], kwargs=[]), pt, ctx)
        if a in ("unsafe_deinit_pointee", "destroy_pointee") and not e.args and not e.kwargs:
            return f"m2v_raw_deinit::<{et.rust()}>({code}, 0i64, {self.heap(et, True, ctx, kill=True)})", UNIT
        raise err(sp, f"untracked pointer.{a} is not modeled")

    def ptr_method(self, f: A.Attribute, e: A.Call, ctx: Ctx) -> tuple[str, RType]:
        sp = e.span
        base, pt, rv = self.ptr_expr(f.value, ctx)
        et = pt.args[0]
        a = f.attr
        if a in ("unsafe_deinit_pointee", "destroy_pointee") and not e.args and not e.kwargs and not ctx.in_spec:
            if et == STRING:
                mut, _ = self.ptr_parts(pt)
                if not mut or rv.conv == "read":
                    raise err(sp, "destroying through an immutable pointer")
                b = ctx.fresh("base")
                ctx.pre.append((f"let {b}: i64 = {base};", sp))
                return f"{rv.rust}.deinit_str({b}, 0i64)", UNIT  # the slot is uninitialized afterwards
            if not self.is_copy_type(et):
                raise err(sp, f"{a}() of {et} elements")
            return "()", UNIT  # destroying a trivially copyable value has no effect
        if a == "unsafe_offset" and len(e.args) == 1 and not e.kwargs:
            off = self.ptr_offset(base, rv, e.args[0], ctx, sp)
            if ctx.in_spec:
                return off, pt
            tmp = ctx.fresh("p")
            kc = off[len(base) + 4:-1]  # `({base} + {k})`
            # pointer arithmetic must stay inside the allocation (or one past its end); the shift lemma relates
            # facts about the new pointer to facts about its base
            return (f"{{ let {tmp}: i64 = {off}; proof {{ assert(0 <= {tmp} <= {rv.rust}@.len()); "
                    f"lemma_ptr_shift::<{et.rust()}>({base} as int, ({kc}) as int, {tmp} as int); }} {tmp} }}", pt)
        if ctx.in_spec:
            raise err(sp, f"pointer.{a} in a spec")
        if a in ("unsafe_write", "init_pointee_move", "init_pointee_copy") and len(e.args) == 1:
            self.emit_ptr_write(f.value, None, e.args[0], ctx, sp, init=True)
            return "()", UNIT
        if a == "unsafe_load" and not e.args:
            w = self.const_eval(e.params[0]) if e.params else 1
            if isinstance(w, bool) or w < 1 or w & (w - 1) or w > simd_rs.MAX_LANES:
                raise err(sp, "unsafe_load width must be a power of two up to 64")
            if w == 1:
                if not self.is_copy_type(et):
                    raise err(sp, f"unsafe_load of {et} elements")
                return f"{rv.rust}.read({base}, 0i64)", et
            return f"{self.simd_helper(simd_rs.region_load(et.rust(), w))}(&{rv.rust}, {base})", simd_of(et, w)
        if a == "unsafe_strided_load" and len(e.args) == 1 and not e.kwargs:
            w = self.const_eval(e.params[0]) if len(e.params) == 1 else None
            if w is None or isinstance(w, bool) or w < 1 or w & (w - 1) or w > simd_rs.MAX_LANES:
                raise err(sp, "unsafe_strided_load[width=w](stride): w a power of two up to 64")
            if not (et.is_int or et == BOOL):
                raise err(sp, f"unsafe_strided_load of {et} elements")
            st, stt = self.expr(e.args[0], ctx, want=INT)
            if stt != INT:
                raise err(sp, "the stride is an Int")
            o, sv = ctx.fresh("off"), ctx.fresh("st")
            ctx.pre.append((f"let {o}: i64 = {base};", sp))
            ctx.pre.append((f"let {sv}: i64 = {st};", sp))
            return f"{self.simd_helper(simd_rs.region_strided_load(et.rust(), w))}(&{rv.rust}, {o}, {sv})", simd_of(et, w)
        if a == "unsafe_strided_store" and len(e.args) == 2 and not e.kwargs:
            mut, _ = self.ptr_parts(pt)
            if not mut or rv.conv == "read":
                raise err(sp, "storing through an immutable pointer")
            vc, vt = self.expr(e.args[0], ctx, want=et)
            w = self.const_eval(e.params[0]) if len(e.params) == 1 else None
            if vt.kind != "simd" or vt.args[0] != et or w != int(vt.name):
                raise err(sp, f"unsafe_strided_store[width=w] of {vt} through a pointer to {et}")
            st, stt = self.expr(e.args[1], ctx, want=INT)
            if stt != INT:
                raise err(sp, "the stride is an Int")
            dst = rv.rust if rv.conv == "mut" else f"&mut {rv.rust}"
            o, v, sv = ctx.fresh("off"), ctx.fresh("v"), ctx.fresh("st")
            ctx.pre.append((f"let {o}: i64 = {base};", sp))
            ctx.pre.append((f"let {v}: {vt.rust()} = {vc};", sp))
            ctx.pre.append((f"let {sv}: i64 = {st};", sp))
            return f"{self.simd_helper(simd_rs.region_strided_store(et.rust(), w))}({dst}, {o}, {sv}, {v})", UNIT
        if a == "unsafe_store" and len(e.args) == 1:
            mut, _ = self.ptr_parts(pt)
            if not mut or rv.conv == "read":
                raise err(sp, "storing through an immutable pointer")
            vc, vt = self.expr(e.args[0], ctx, want=et)
            if vt == et:
                self.emit_ptr_write(f.value, None, e.args[0], ctx, sp)
                return "()", UNIT
            if vt.kind != "simd" or vt.args[0] != et:
                raise err(sp, f"unsafe_store of {vt} through a pointer to {et}")
            dst = rv.rust if rv.conv == "mut" else f"&mut {rv.rust}"
            o, v = ctx.fresh("off"), ctx.fresh("v")
            ctx.pre.append((f"let {o}: i64 = {base};", sp))
            ctx.pre.append((f"let {v}: {vt.rust()} = {vc};", sp))
            return f"{self.simd_helper(simd_rs.region_store(et.rust(), int(vt.name)))}({dst}, {o}, {v})", UNIT
        raise err(sp, f"pointer.{a} is not modeled")

    def memory_call(self, name: str, e: A.Call, ctx: Ctx) -> tuple[str, RType]:
        sp = e.span
        if ctx.in_spec:
            raise err(sp, f"{name}() in a spec")
        if name == "alloc":
            lay = e.args[0] if len(e.args) == 1 and not e.kwargs else None
            if isinstance(lay, A.Call) and isinstance(lay.func, A.Attribute) and lay.func.attr == "single" \
                    and not lay.args and not lay.kwargs and isinstance(lay.func.value, A.Subscript) \
                    and isinstance(lay.func.value.value, A.Name) and lay.func.value.value.id == "Layout":
                # `Layout[T].single()`: one element
                lay = A.Call(lay.span, A.Name(lay.span, "Layout"), [], [("count", A.IntLit(lay.span, 1))],
                             list(lay.func.value.index))
            if lay is not None and not (isinstance(lay, A.Call) and isinstance(lay.func, A.Name) and lay.func.id == "Layout"):
                lc, lt = self.expr(lay, ctx)  # a Layout value (`alloc(layout)`, `alloc(Self._layout)`)
                if lt.kind != "layout":
                    raise err(sp, "alloc(Layout[T](count=n)) / alloc(Layout[T].single())")
                et = lt.args[0]
                if et.kind not in ("int", "bool", "float", "struct", "string", "raw", "optional"):
                    raise err(sp, f"allocating {et} elements")
                return f"MRegion::<{et.rust()}>::alloc({lc})", RType("region", "", (et,))
            if not (isinstance(lay, A.Call) and isinstance(lay.func, A.Name) and lay.func.id == "Layout"
                    and len(lay.params) == 1 and not lay.args and len(lay.kwargs) == 1 and lay.kwargs[0][0] == "count"):
                raise err(sp, "alloc(Layout[T](count=n)) / alloc(Layout[T].single())")
            et = self.resolve_type(self.type_from_expr(lay.params[0]))
            if et.kind not in ("int", "bool", "float", "struct", "string"):
                raise err(sp, f"allocating {et} elements")
            # (elements that are not trivially copyable can be allocated and freed; accesses are rejected)
            n, nt = self.expr(lay.kwargs[0][1], ctx, want=INT)
            if nt != INT:
                raise err(sp, "the count is Int")
            return f"MRegion::<{et.rust()}>::alloc({n})", RType("region", "", (et,))
        a = e.args[0] if len(e.args) == 1 else None
        a = a.value if isinstance(a, A.Transfer) else a
        at_ = self.peek_type(a, ctx) if isinstance(a, A.Name) else None
        if a is not None and (not isinstance(a, A.Name) or (at_ is not None and at_.kind == "raw")):
            code_, t_ = self.expr(a, ctx)
            if t_.kind != "raw":
                raise err(sp, "dealloc(allocation^)")
            fe_ = t_.args[1] if len(t_.args) == 2 else t_.args[0]  # (a bitcast view frees its byte block)
            return f"m2v_raw_free::<{fe_.rust()}>({code_}, {self.heap(fe_, True, ctx, kill=True)})", UNIT  # untracked memory
        if not isinstance(a, A.Name):
            raise err(sp, "dealloc(allocation^)")
        v = ctx.lookup(a.id)
        if v is None or v.type.kind != "region" or v.conv != "local":
            raise err(sp, "dealloc of something that is not a local allocation")
        if a.id in ctx.freed:
            raise err(sp, f"`{a.id}` deallocated twice")
        ctx.freed.add(a.id)
        return "()", UNIT

    # ---- linear ghost tokens (Phase 5c): `@ghost` structs are Verus `tracked struct`s

    def token_struct(self, info: TokenInfo) -> None:
        d = info.decl
        self.line(f"pub tracked struct {rname(info.name)} {{", d.span)
        self.indent += 1
        for (fname, ft), f in zip(info.fields, d.fields):
            mode = "tracked" if ft.kind in ("token", "tmap") else "ghost"
            self.line(f"pub {mode} {rname(fname)}: {ft.rust()},", f.span)
        self.indent -= 1
        self.line("}")
        self.line("")
        self.line(f"impl {rname(info.name)} {{")
        self.indent += 1
        for m in d.methods:  # (without `__init__`, a token can only arrive as an argument)
            self.token_method(info, m)
        self.indent -= 1
        self.line("}")
        self.line("")

    def token_param(self, p: A.Param, ctx: Ctx) -> str:
        t = self.resolve_type(p.type, spec_fn=True)
        rn = rname(p.name)
        if t.kind == "token":
            inner = {"read": f"&{t.rust()}", "mut": f"&mut {t.rust()}", "var": t.rust()}.get(p.convention)
            if inner is None:
                raise err(p.span, f"`{p.convention}` token argument")
            ctx.declare(p.name, Var(rn, t, "mut" if p.convention == "mut" else "read", mutable=p.convention != "read"))
            return f"tracked {rn}: {inner}"
        if p.convention not in ("read",):
            raise err(p.span, "ghost arguments of token methods are read-only values")
        if t.is_integral:
            t = SPECINT
        ctx.declare(p.name, Var(rn, t, "read", mutable=False))
        return f"{rn}: {t.rust()}"

    def token_method(self, info: TokenInfo, m: A.FuncDef) -> None:
        """Token methods are proof functions: `__init__` returns a new tracked value; `mut self` methods take
        `tracked &mut self`, `deinit self` consumes it. Their bodies are ghost code."""
        tt = RType("token", info.name)
        sig = FnSig(m.name, [], UNIT, None, None, "proof", m, rust=rname(m.name))
        ctx = Ctx(sig, "proof")
        if m.ret is not None or m.raises or m.metaparams:
            raise err(m.span, "token methods return nothing (results are stated with @ensures)")
        params = [self.token_param(p, ctx) for p in m.params]
        if m.name == "__init__":
            self.line(f"pub proof fn new({', '.join(params)}) -> (tracked result: {tt.rust()})", m.span)
            self.indent += 1
            ctx.in_spec = True
            self.clauses("requires", m.specs.requires, ctx, "requires")
            ctx.scopes.append({"self": Var("result", tt, "result")})
            self.clauses("ensures", m.specs.ensures, ctx, "ensures")
            ctx.scopes.pop()
            self.indent -= 1
            vals: dict[str, str] = {}
            ftypes = dict(info.fields)
            for st in m.body:
                if isinstance(st, A.Pass) or isinstance(st, A.SpecStmt):
                    continue
                if isinstance(st, A.Assign) and isinstance(st.target, A.Attribute) \
                        and isinstance(st.target.value, A.Name) and st.target.value.id == "self" \
                        and st.target.attr in ftypes and st.target.attr not in vals:
                    ft = ftypes[st.target.attr]
                    if ft.kind in ("seq", "tmap") and isinstance(st.value, A.Call) and not st.value.args \
                            and isinstance(st.value.func, A.Name) and st.value.func.id in ("List", "TrackedMap"):
                        vals[st.target.attr] = "Seq::empty()" if ft.kind == "seq" else "Map::tracked_empty()"
                        continue
                    if ft.kind == "tmap":
                        raise err(st.span, "a TrackedMap field starts empty (`TrackedMap[K, V]()`)")
                    if ft.kind == "token":
                        if not isinstance(st.value, (A.Name, A.Transfer)):
                            raise err(st.span, "a token field is initialized from a token argument (`x^`)")
                        src = st.value.value if isinstance(st.value, A.Transfer) else st.value
                        vals[st.target.attr] = self.expr(src, ctx)[0]
                    else:
                        vals[st.target.attr] = self.spec_coerce(st.value, ctx, ft) if ft.is_integral \
                            else self.cond(st.value, ctx)
                    continue
                raise err(st.span, "a token `__init__` only assigns each field once (`self.f = value`)")
            missing = [f for f, _ in info.fields if f not in vals]
            if missing:
                raise err(m.span, f"`__init__` does not initialize {', '.join(missing)}")
            init = ", ".join(f"{rname(f)}: {vals[f]}" for f, _ in info.fields)
            self.line("{")
            self.line(f"    {rname(info.name)} {{ {init} }}")
            self.line("}")
            self.line("")
            return
        conv = m.self_convention or "read"
        if m.is_static:
            raise err(m.span, "static token methods")
        self_rs = {"read": "tracked &self", "mut": "tracked &mut self", "deinit": "tracked self",
                   "var": "tracked self"}.get(conv)
        if self_rs is None:
            raise err(m.span, f"`{conv} self` in a token method")
        ctx.declare("self", Var("self", tt, "mut" if conv == "mut" else "read", mutable=conv == "mut"))
        self.line(f"pub proof fn {rname(m.name)}({', '.join([self_rs] + params)})", m.span)
        self.indent += 1
        ctx.in_spec = True
        self.clauses("requires", m.specs.requires, ctx, "requires")
        self.clauses("ensures", m.specs.ensures, ctx, "ensures")
        self.indent -= 1
        self.line("{")
        self.indent += 1
        saved = self.cur
        self.cur = ctx
        try:
            ctx.spec_clause = "assert"
            self.block(m.body, ctx)
        finally:
            self.cur = saved
        self.indent -= 1
        self.line("}")
        self.line("")

    def token_place(self, e: A.Expr, ctx: Ctx, mut: bool) -> Optional[tuple[str, RType]]:
        """A token reached as a place: a token variable, `self` in a token method, or a token field of a struct
        (`self.gs`, a `Tracked<T>` field): its tracked code for reading or updating it."""
        if isinstance(e, A.Name):
            v = ctx.lookup(e.id)
            if v is not None and v.type.kind == "token":
                if mut and not v.mutable and v.conv != "local":
                    raise err(e.span, f"`{e.id}` is a read-only token")
                return v.rust, v.type
            return None
        if isinstance(e, A.Attribute):
            bt = self.ghost_type(e.value, ctx)
            if bt is not None and bt.kind == "token" and bt.name in self.tokens:
                inner = self.token_place(e.value, ctx, mut)
                ft = dict(self.tokens[bt.name].fields).get(e.attr)
                if inner is not None and ft is not None and ft.kind == "token":
                    return f"{inner[0]}.{rname(e.attr)}", ft
                return None
            if bt is not None and bt.kind == "struct":
                ft = self.field_type(bt, e.attr, e.span)
                if ft.kind == "token":
                    saved = ctx.in_spec
                    try:
                        base, _ = (self.place(e.value, ctx) if mut else self.expr(e.value, ctx))
                    finally:
                        ctx.in_spec = saved
                    return f"{base}.{rname(e.attr)}.{'borrow_mut' if mut else 'borrow'}()", ft
        return None

    def ghost_key(self, k: A.Expr, kt: RType, ctx: Ctx) -> str:
        """A ghost argument, bound before any mutable borrow of the ghost state (Rust's borrow rules)."""
        saved = ctx.in_spec
        ctx.in_spec = True
        try:
            code = self.spec_coerce(k, ctx, kt) if kt.is_integral else self.expr(k, ctx, want=kt)[0]
        finally:
            ctx.in_spec = saved
        g = ctx.fresh("gk")
        ctx.pre.append((f"let ghost {g}: {kt.rust()} = {code};" if ctx.mode == "exec" else f"let {g}: {kt.rust()} = {code};", k.span))
        return g

    def tmap_op(self, f: A.Attribute, e: A.Call, ctx: Ctx, want_token: bool = False) -> tuple[str, RType]:
        """TrackedMap operations (vstd's tracked `Map`): insert/remove/borrow tokens; keys are ghost values."""
        sp = e.span
        a = f.attr
        mt = self.ghost_type(f.value, ctx)
        assert mt is not None and mt.kind == "tmap"
        kt, vt = mt.args
        if not isinstance(f.value, A.Attribute):
            raise err(sp, "a TrackedMap is used through its field (`state.perms`)")
        mut = a in ("tracked_insert", "tracked_remove", "tracked_borrow_mut")
        if e.kwargs or len(e.args) != (2 if a == "tracked_insert" else 1):
            raise err(sp, f"TrackedMap.{a} arguments")
        k = self.ghost_key(e.args[0], kt, ctx)
        place = self.token_place(f.value.value, ctx, mut)
        if place is None:
            raise err(sp, "a TrackedMap field of a token (or of a struct's ghost-state field)")
        m = f"{place[0]}.{rname(f.value.attr)}"
        if a == "tracked_insert":
            tok = self.token_arg(e.args[1], vt, "var", ctx)
            call = f"{m}.tracked_insert({k}, {tok})"
            return (call if ctx.mode == "proof" else f"proof {{ {call}; }}"), UNIT
        if not want_token:
            raise err(sp, f"TrackedMap.{a} gives a token: bind it (`var t = ...`) or pass it as a permission")
        return f"{m}.{a}({k})", vt

    def ghost_field_assign(self, target: A.Attribute, value: A.Expr, ctx: Ctx, sp: Span) -> bool:
        """`state.f = ghost(e)` / `self.f = e` in a token method: update a ghost field of a token place."""
        place = self.token_place(target.value, ctx, True)
        if place is None:
            return False
        tt = place[1]
        if tt.name not in self.tokens:
            raise err(sp, f"assigning a field of {tt}")
        ft = dict(self.tokens[tt.name].fields).get(target.attr)
        if ft is None or ft.kind in ("token", "tmap"):
            raise err(sp, f"`{target.attr}` is not a ghost value field of `{tt.name}`")
        saved = ctx.in_spec
        ctx.in_spec = True
        try:
            code = self.spec_coerce(value, ctx, ft) if ft.is_integral else self.expr(value, ctx, want=ft)[0]
        finally:
            ctx.in_spec = saved
        g = ctx.fresh("gv")
        stmt = f"let {g} = {code}; {place[0]}.{rname(target.attr)} = {g};"
        self.line(stmt if ctx.mode == "proof" else f"proof {{ {stmt} }}", sp)
        return True

    def token_var(self, e: A.Expr, ctx: Ctx) -> Optional[tuple[A.Name, Var, bool]]:
        """`t` / `t^` naming a token variable: (name, var, moved)."""
        moved = isinstance(e, A.Transfer)
        x = e.value if moved else e
        if isinstance(x, A.Name):
            v = ctx.lookup(x.id)
            if v is not None and v.type.kind == "token":
                return x, v, moved
        return None

    def tracked_ref(self, v: Var, how: str) -> str:
        """A token variable as a borrow (`read`/`mut`) or value (`var`) of its tracked value."""
        if how == "var":
            return v.rust
        if v.conv in ("read", "mut"):
            return f"&mut *{v.rust}" if how == "mut" else f"&*{v.rust}"  # already a tracked reference
        return f"&mut {v.rust}" if how == "mut" else f"&{v.rust}"

    def token_arg(self, a: A.Expr, pt: RType, conv: str, ctx: Ctx) -> str:
        tv = self.token_var(a, ctx)
        if tv is not None:
            _, v, _ = tv
            if v.type != pt:
                raise err(a.span, f"passing {v.type} where {pt} is expected")
            if getattr(v, "unattached", False):
                raise err(a.span, "a PointsTo that is not attached to a cell (create the cell from it first)")
            if conv == "mut" and not v.mutable and v.conv != "local":
                raise err(a.span, "passing a read-only token as `mut`")
            return self.tracked_ref(v, conv)
        if conv == "var" and isinstance(a, A.Call) and isinstance(a.func, A.Name) and a.func.id in self.tokens:
            return self.token_new(a, ctx)
        if isinstance(a, A.Call) and isinstance(a.func, A.Attribute) \
                and a.func.attr in ("tracked_borrow", "tracked_borrow_mut") \
                and (self.ghost_type(a.func.value, ctx) or UNIT).kind == "tmap":
            if (conv == "mut") != (a.func.attr == "tracked_borrow_mut") or conv == "var":
                raise err(a.span, f"`{a.func.attr}` lends a token for {'writing' if conv == 'mut' else 'reading'}: use "
                                  f"`{'tracked_borrow_mut' if conv == 'mut' else 'tracked_borrow'}`")
            code, vt = self.tmap_op(a.func, a, ctx, want_token=True)
            if vt != pt:
                raise err(a.span, f"passing {vt} where {pt} is expected")
            return code
        raise err(a.span, "a token argument is a token variable (`t`, or `t^` to give it away)")

    def token_new(self, e: A.Call, ctx: Ctx) -> str:
        """`Ticket(args)`: the proof constructor (its arguments are ghost values)."""
        info = self.tokens[e.func.id]  # type: ignore[union-attr]
        init = next((m for m in info.decl.methods if m.name == "__init__"), None)
        if init is None:
            raise err(e.span, f"`{info.name}` has no `__init__`")
        if e.kwargs or len(e.args) != len(init.params):
            raise err(e.span, f"`{info.name}(...)` takes {len(init.params)} arguments")
        saved = ctx.in_spec
        args = []
        try:
            for p, a in zip(init.params, e.args):
                t = self.resolve_type(p.type, spec_fn=True)
                if t.kind == "token":
                    ctx.in_spec = saved
                    args.append(self.token_arg(a, t, "var", ctx))
                    continue
                ctx.in_spec = True
                args.append(self.spec_coerce(a, ctx, SPECINT) if t.is_integral else self.cond(a, ctx))
        finally:
            ctx.in_spec = saved
        return f"{rname(info.name)}::new({', '.join(args)})"

    def token_decl(self, s: A.VarDecl, ctx: Ctx) -> bool:
        """`var t = Ticket(...)`, `var t = f(...)` (a function returning a token), `var u = t^`,
        `var perm = PointsTo[T]()`, `var cell = PCell[T](perm)`."""
        v = s.value
        sp = s.span
        if v is None:
            return False
        name = rname(s.name)
        if isinstance(v, A.Call) and isinstance(v.func, A.Name) and v.func.id in self.tokens and ctx.lookup(v.func.id) is None:
            code = self.token_new(v, ctx)
            self.line(f"let tracked mut {name} = {code};", sp)
            ctx.declare(s.name, Var(name, RType("token", v.func.id), "local"))
            return True
        if isinstance(v, A.Call) and isinstance(v.func, A.Attribute) and v.func.attr == "tracked_remove" \
                and (self.ghost_type(v.func.value, ctx) or UNIT).kind == "tmap":
            code, vt = self.tmap_op(v.func, v, ctx, want_token=True)
            self.line(f"let tracked mut {name} = {code};" if ctx.mode == "exec" else f"let tracked mut {name} = {code};", sp)
            ctx.declare(s.name, Var(name, vt, "local"))
            return True
        tv = self.token_var(v, ctx)
        if tv is not None:
            _, tvar, moved = tv
            if not moved:
                raise err(sp, "tokens are moved with `^` (they cannot be copied)")
            if tvar.conv in ("read", "mut"):
                raise err(sp, "moving a borrowed token")
            self.line(f"let tracked mut {name} = {tvar.rust};", sp)
            ctx.declare(s.name, Var(name, tvar.type, "local"))
            return True
        if isinstance(v, A.Call) and self.m2v_imported and isinstance(v.func, A.Name) \
                and v.func.id in ("PPtr",) and ctx.lookup(v.func.id) is None:
            # `PPtr[T](perm, v)` / `PPtr[T](perm)`: vstd's `PPtr::new(v)` / `PPtr::empty()`
            t = self.resolve_type(A.TypeRef(v.func.id, [self.type_from_expr(x) for x in v.params], sp))
            et = t.args[0]
            if et.kind == "struct" and not self.structs[et.name].is_copy:
                raise err(sp, f"PPtr[{et}]: the struct must be ImplicitlyCopyable with trivial fields (vstd reads copy it)")
            if not 1 <= len(v.args) <= 2 or v.kwargs or not isinstance(v.args[0], A.Name):
                raise err(sp, "PPtr[T](perm, value) or PPtr[T](perm) with the fresh permission variable")
            pv = ctx.lookup(v.args[0].id)
            if pv is None or pv.type != RType("token", "PtrPointsTo", t.args):
                raise err(sp, f"PPtr[{et}](perm, ...) needs a PtrPointsTo[{et}] variable")
            if pv.conv in ("read", "mut") or not getattr(pv, "unattached", False):
                raise err(sp, "PPtr[T](perm, ...) needs a fresh local permission (`PtrPointsTo[T]()`)")
            pn = ctx.fresh(rname(v.args[0].id))
            if len(v.args) == 2:
                vc, vt = self.expr(v.args[1], ctx, want=et, consume=True)
                if vt != et:
                    raise err(sp, f"PPtr[{et}] initialized with {vt}")
                self.line(f"let ({name}, Tracked(mut {pn})) = PPtr::<{et.rust()}>::new({vc});", sp)
            else:
                self.line(f"let ({name}, Tracked(mut {pn})) = PPtr::<{et.rust()}>::empty();", sp)
            ctx.declare(s.name, Var(name, t, "local", mutable=False))
            ctx.declare(v.args[0].id, Var(pn, pv.type, "local"))  # `perm` is now this allocation's permission
            return True
        if isinstance(v, A.Call) and self.m2v_imported and isinstance(v.func, A.Name) \
                and v.func.id == "AtomicInvariant" and ctx.lookup(v.func.id) is None:
            # `AtomicInvariant[K, V, "pred"](k, token^)`: vstd's `AtomicInvariant::new(k, token, ns)` (requires pred)
            if len(v.params) != 3 or not isinstance(v.params[2], A.StrLit) or len(v.args) != 2 or v.kwargs:
                raise err(sp, 'AtomicInvariant[K, V, "pred"](k, token^)')
            t = self.inv_type(self.type_from_expr(v.params[0]), self.type_from_expr(v.params[1]), v.params[2].value, sp)
            kt, vt = t.args
            saved = ctx.in_spec
            ctx.in_spec = True
            try:
                kc = self.spec_coerce(v.args[0], ctx, kt) if kt.is_integral else self.expr(v.args[0], ctx, want=kt)[0]
            finally:
                ctx.in_spec = saved
            if not isinstance(v.args[1], A.Transfer):
                raise err(sp, "the token is given to the invariant: `token^`")
            tok = self.token_arg(v.args[1], vt, "var", ctx)
            self.line(f"let tracked {name} = AtomicInvariant::<{kt.rust()}, {vt.rust()}, M2vPred_{v.params[2].value}>"
                      f"::new({kc}, {tok}, 0);", sp)
            ctx.declare(s.name, Var(name, t, "local", mutable=False))
            return True
        if isinstance(v, A.Call) and self.m2v_imported and isinstance(v.func, A.Name) \
                and v.func.id.startswith("PAtomic") and v.func.id in self.M2V_NAMES and ctx.lookup(v.func.id) is None:
            # `PAtomicU64(perm, v)`: vstd's `PAtomicU64::new(v)`, which returns the atomic's permission
            t = self.resolve_type(A.TypeRef(v.func.id, [], sp))
            if len(v.args) != 2 or v.kwargs or not isinstance(v.args[0], A.Name):
                raise err(sp, f"{v.func.id}(perm, value) with the fresh permission variable")
            pt = RType("token", "Permission" + t.name, t.args)
            pv = ctx.lookup(v.args[0].id)
            if pv is None or pv.type != pt or pv.conv in ("read", "mut") or not getattr(pv, "unattached", False):
                raise err(sp, f"{v.func.id}(perm, ...) needs a fresh local {pt} (`{pt}()`)")
            vc, vt = self.expr(v.args[1], ctx, want=t.args[0])
            if vt != t.args[0]:
                raise err(sp, f"{v.func.id} initialized with {vt}")
            pn = ctx.fresh(rname(v.args[0].id))
            self.line(f"let ({name}, Tracked(mut {pn})) = {t.rust()}::new({vc});", sp)
            ctx.declare(s.name, Var(name, t, "local", mutable=False))
            ctx.declare(v.args[0].id, Var(pn, pt, "local"))
            return True
        if isinstance(v, A.Call) and self.m2v_imported and isinstance(v.func, A.Name) \
                and (v.func.id in ("PointsTo", "PCell", "PtrPointsTo") or v.func.id.startswith("Permission")) \
                and v.func.id in self.M2V_NAMES and ctx.lookup(v.func.id) is None:
            t = self.resolve_type(A.TypeRef(v.func.id, [self.type_from_expr(x) for x in v.params], sp))
            if t.kind == "token":
                if v.args or v.kwargs:
                    raise err(sp, f"{v.func.id}() takes no arguments")
                nv = Var(name, t, "local")
                setattr(nv, "unattached", True)  # a permission for the next cell created from it
                ctx.declare(s.name, nv)
                return True
            # `PCell[T](perm)`: vstd's `PCell::empty()`, which returns the new cell's permission
            if len(v.args) != 1 or v.kwargs or not isinstance(v.args[0], A.Name):
                raise err(sp, "PCell[T](perm) takes the fresh permission variable")
            pv = ctx.lookup(v.args[0].id)
            if pv is None or pv.type != RType("token", "PointsTo", t.args):
                raise err(sp, f"PCell[{t.args[0]}](perm) needs a PointsTo[{t.args[0]}] variable")
            if pv.conv in ("read", "mut"):
                raise err(sp, "PCell[T](perm) needs a local permission variable")
            pn = ctx.fresh(rname(v.args[0].id))
            self.line(f"let (mut {name}, Tracked(mut {pn})) = PCell::<{t.args[0].rust()}>::empty();", sp)
            ctx.declare(s.name, Var(name, t, "local"))
            ctx.declare(v.args[0].id, Var(pn, pv.type, "local"))  # `perm` is now this cell's permission
            return True
        if isinstance(v, A.Call):
            t = self.peek_type(v, ctx)
            if t is not None and t.kind == "token":
                code, _ = self.expr(v, ctx)
                self.line(f"let Tracked(mut {name}) = {code};", sp)
                ctx.declare(s.name, Var(name, t, "local"))
                return True
        return False

    def token_method_call(self, f: A.Attribute, e: A.Call, ctx: Ctx) -> tuple[str, RType]:
        tv = self.token_var(f.value, ctx)
        assert tv is not None
        _, v, moved = tv
        sp = e.span
        if v.type.name.startswith("AtomicInvariant:"):
            if ctx.in_spec and f.attr in ("constant", "namespace") and not e.args:
                recv = self.expr(tv[0], ctx)[0]
                return (f"{recv}.constant()", v.type.args[0]) if f.attr == "constant" else (f"{recv}.namespace()", SPECINT)
            raise err(sp, f"AtomicInvariant.{f.attr} (open it with `with open_atomic_invariant(inv) as tok:`; "
                          "specs use constant())")
        if v.type.name.startswith("Permission"):
            if ctx.in_spec:
                return self.atomic_perm_spec(f.attr, self.expr(tv[0], ctx)[0], v.type, e)
            raise err(sp, f"{v.type.name}.{f.attr} (the spec accessors are patomic() and value())")
        if v.type.name == "PtrPointsTo":
            if ctx.in_spec:
                return self.ptr_perm_spec(f.attr, self.expr(tv[0], ctx)[0], v.type, e)
            raise err(sp, f"PtrPointsTo.{f.attr} (the spec accessors are pptr(), is_init(), is_uninit(), value())")
        if v.type.name == "PointsTo":
            if ctx.in_spec:
                a = f.attr
                recv, _ = self.expr(tv[0], ctx)  # old()/final() for `mut` permissions in postconditions
                if a in ("id", "is_init", "is_uninit") and not e.args:
                    return f"{recv}.{a}()", (RType("cellid") if a == "id" else BOOL)
                if a == "value" and not e.args:
                    et = v.type.args[0]
                    return (f"({recv}.value() as int)", SPECINT) if et.is_int else (f"{recv}.value()", et)
            raise err(sp, f"PointsTo.{f.attr} (the spec accessors are id(), is_init(), is_uninit(), value())")
        info = self.tokens[v.type.name]
        m = next((x for x in info.decl.methods if x.name == f.attr), None)
        if m is None or m.name == "__init__":
            raise err(sp, f"`{info.name}` has no method `{f.attr}`")
        conv = m.self_convention or "read"
        if conv in ("deinit", "var") and not moved:
            raise err(sp, f"`{f.attr}` consumes the token: call it as `t^.{f.attr}()`")
        if conv == "mut" and not v.mutable and v.conv != "local":
            raise err(sp, f"`{f.attr}` needs a mutable token")
        if e.kwargs or len(e.args) != len(m.params):
            raise err(sp, f"`{f.attr}` takes {len(m.params)} arguments")
        saved = ctx.in_spec
        args = []
        try:
            for p, a in zip(m.params, e.args):
                t = self.resolve_type(p.type, spec_fn=True)
                if t.kind == "token":
                    ctx.in_spec = False
                    args.append(self.token_arg(a, t, p.convention, ctx))
                    continue
                ctx.in_spec = True
                args.append(self.spec_coerce(a, ctx, SPECINT) if t.is_integral else self.cond(a, ctx))
        finally:
            ctx.in_spec = saved
        recv = v.rust
        call = f"{recv}.{rname(f.attr)}({', '.join(args)})"
        if ctx.mode == "proof" or ctx.in_spec:
            return call, UNIT
        return f"proof {{ {call}; }}", UNIT

    def inv_type(self, kref: A.TypeRef, vref: A.TypeRef, pred: str, sp: Span) -> RType:
        kt, vt = self.resolve_type(kref), self.resolve_type(vref)
        if kt.is_integral:
            kt = SPECINT
        if vt.kind != "token":
            raise err(sp, f"an AtomicInvariant holds a token (a permission or a @ghost struct), got {vt}")
        cands = self.fns.get(pred, [])
        if len(cands) != 1 or cands[0].mode != "spec" or cands[0].ret != BOOL or len(cands[0].params) != 2:
            raise err(sp, f"the AtomicInvariant predicate `{pred}` must be a @spec function (k, token) -> Bool")
        self.inv_preds[pred] = (kt, vt)
        return RType("token", f"AtomicInvariant:{pred}", (kt, vt))

    def emit_inv_preds(self) -> None:
        for pred, (kt, vt) in self.inv_preds.items():
            sig = self.fns[pred][0]
            self.line(f"pub struct M2vPred_{pred};")
            self.line(f"impl InvariantPredicate<{kt.rust()}, {vt.rust()}> for M2vPred_{pred} {{")
            self.line(f"    open spec fn inv(k: {kt.rust()}, v: {vt.rust()}) -> bool {{ {sig.rust}(k, v) }}")
            self.line("}")

    def ptr_perm_spec(self, a: str, recv: str, pt: RType, e: A.Call) -> tuple[str, RType]:
        if e.args or e.kwargs:
            raise err(e.span, f"PtrPointsTo.{a}() takes no arguments")
        et = pt.args[0]
        if a == "pptr":
            return f"{recv}.pptr()", RType("pptr", "", (et,))
        if a in ("is_init", "is_uninit"):
            return f"{recv}.{a}()", BOOL
        if a == "value":
            return (f"({recv}.value() as int)", SPECINT) if et.is_int else (f"{recv}.value()", et)
        raise err(e.span, f"PtrPointsTo.{a} (the spec accessors are pptr(), is_init(), is_uninit(), value())")

    def atomic_perm_spec(self, a: str, recv: str, pt: RType, e: A.Call) -> tuple[str, RType]:
        if e.args or e.kwargs:
            raise err(e.span, f"{pt.name}.{a}() takes no arguments")
        if a == "patomic":
            return f"{recv}.view().patomic", RType("atomicid")
        if a == "value":
            vt = pt.args[0]
            return (f"({recv}.view().value as int)", SPECINT) if vt.is_int else (f"{recv}.view().value", vt)
        raise err(e.span, f"{pt.name}.{a} (the spec accessors are patomic() and value())")

    ATOMIC_OPS = {"load": "read", "store": "mut", "swap": "mut", "compare_exchange": "mut",
                  "compare_exchange_weak": "mut", "fetch_add": "mut", "fetch_sub": "mut", "fetch_add_wrapping": "mut",
                  "fetch_sub_wrapping": "mut", "fetch_and": "mut", "fetch_or": "mut", "fetch_xor": "mut",
                  "fetch_nand": "mut", "fetch_max": "mut", "fetch_min": "mut", "into_inner": "var"}

    def patomic_method(self, f: A.Attribute, e: A.Call, ctx: Ctx) -> tuple[str, RType]:
        """vstd `atomic` operations: each presents the atomic's permission (sequentially consistent)."""
        sp = e.span
        code, at = self.expr(f.value, ctx)
        vt = at.args[0]
        a = f.attr
        if ctx.in_spec:
            if a == "id" and not e.args:
                return f"{code}.id()", RType("atomicid")
            raise err(sp, f"PAtomic.{a} in a spec (use the permission: perm.value())")
        how = self.ATOMIC_OPS.get(a)
        if how is None or e.kwargs:
            raise err(sp, f"PAtomic.{a} is not modeled ({', '.join(self.ATOMIC_OPS)})")
        if vt == BOOL and a.startswith("fetch_") and a not in ("fetch_and", "fetch_or", "fetch_xor", "fetch_nand"):
            raise err(sp, f"PAtomicBool.{a} (Bool atomics have load/store/swap/compare_exchange and the logical fetches)")
        nvals = {"load": 0, "into_inner": 0, "compare_exchange": 2, "compare_exchange_weak": 2}.get(a, 1)
        if len(e.args) != 1 + nvals:
            raise err(sp, f"PAtomic.{a} takes the permission and {nvals} value(s)")
        if how == "var" and not isinstance(e.args[0], A.Transfer):
            raise err(sp, f"`{a}` consumes the permission: pass it as `perm^`")
        perm = f"Tracked({self.token_arg(e.args[0], RType('token', 'Permission' + at.name, at.args), how, ctx)})"
        vals = []
        for x in e.args[1:]:
            xc, xt = self.expr(x, ctx, want=vt)
            if xt != vt:
                raise err(sp, f"PAtomic{at.name}.{a}({xt})")
            vals.append(xc)
        call = f"{code}.{a}({', '.join([perm] + vals)})"
        if a in ("compare_exchange", "compare_exchange_weak"):
            return f"{call}.is_ok()", BOOL  # Mojo's compare_exchange reports success as a Bool
        return call, (UNIT if a == "store" else vt)

    def pptr_method(self, f: A.Attribute, e: A.Call, ctx: Ctx) -> tuple[str, RType]:
        """vstd `simple_pptr` operations: each presents the allocation's permission."""
        sp = e.span
        if ctx.in_spec:
            raise err(sp, f"PPtr.{f.attr} in a spec (state facts with the permission: perm.value())")
        code, pt = self.expr(f.value, ctx)
        et = pt.args[0]
        a = f.attr
        perm_t = RType("token", "PtrPointsTo", (et,))

        def perm(x: A.Expr, how: str) -> str:
            return f"Tracked({self.token_arg(x, perm_t, how, ctx)})"

        def val(x: A.Expr) -> str:
            vc, vt = self.expr(x, ctx, want=et, consume=True)
            if vt != et:
                raise err(sp, f"PPtr[{et}].{a}({vt})")
            return vc
        if e.kwargs:
            raise err(sp, f"PPtr.{a} keyword arguments")
        if a in ("write", "put") and len(e.args) == 2:
            return f"{code}.{a}({perm(e.args[0], 'mut')}, {val(e.args[1])})", UNIT
        if a == "replace" and len(e.args) == 2:
            return f"{code}.replace({perm(e.args[0], 'mut')}, {val(e.args[1])})", et
        if a == "take" and len(e.args) == 1:
            return f"{code}.take({perm(e.args[0], 'mut')})", et
        if a == "read" and len(e.args) == 1:
            return f"{code}.read({perm(e.args[0], 'read')})", et
        if a in ("free", "into_inner") and len(e.args) == 1:
            if not isinstance(e.args[0], A.Transfer):
                raise err(sp, f"`{a}` consumes the permission: pass it as `perm^`")
            return f"{code}.{a}({perm(e.args[0], 'var')})", (UNIT if a == "free" else et)
        raise err(sp, f"PPtr.{a} is not modeled (read, write, put, take, replace, free, into_inner)")

    def pcell_method(self, f: A.Attribute, e: A.Call, ctx: Ctx) -> tuple[str, RType]:
        sp = e.span
        recv_e = f.value.value if isinstance(f.value, A.Transfer) else f.value
        code, ct = self.expr(recv_e, ctx)
        et = ct.args[0]
        a = f.attr
        if ctx.in_spec:
            if a == "id" and not e.args:
                return f"{code}.id()", RType("cellid")
            raise err(sp, f"PCell.{a} in a spec (use perm.value())")
        perm_t = RType("token", "PointsTo", (et,))

        def perm(x: A.Expr, how: str) -> str:
            return f"Tracked({self.token_arg(x, perm_t, how, ctx)})"
        if a in ("put", "replace") and len(e.args) == 2 and not e.kwargs:
            vc, vt = self.expr(e.args[1], ctx, want=et)
            if vt != et:
                raise err(sp, f"PCell[{et}].{a}({vt})")
            r = f"{code}.{a}({perm(e.args[0], 'mut')}, {vc})"
            return r, (UNIT if a == "put" else et)
        if a == "take" and len(e.args) == 1 and not e.kwargs:
            return f"{code}.take({perm(e.args[0], 'mut')})", et
        if a == "borrow" and len(e.args) == 1 and not e.kwargs:
            return f"*{code}.borrow({perm(e.args[0], 'read')})", et
        if a == "into_inner" and len(e.args) == 1 and not e.kwargs and isinstance(f.value, A.Transfer):
            return f"{code}.into_inner({perm(e.args[0], 'var')})", et
        raise err(sp, f"PCell.{a} is not modeled (put, take, replace, borrow, into_inner)")

    # ---- Spans (Phase 5b): windows over a List/Array variable or a Span argument's slice

    def is_span_expr(self, e: A.Expr, ctx: Ctx) -> bool:
        """Does `e` denote a Span in executable code (a span variable, `Span(x)`, a slice, a subspan)?"""
        if isinstance(e, A.Name):
            v = ctx.lookup(e.id)
            return v is not None and v.span is not None
        if isinstance(e, A.Call) and isinstance(e.func, A.Name) and e.func.id == "Span" and ctx.lookup("Span") is None:
            return True
        if isinstance(e, A.Call) and isinstance(e.func, A.Name) and e.func.id == "iter" and ctx.lookup("iter") is None \
                and len(e.args) == 1 and isinstance(e.args[0], A.Name):
            v = ctx.lookup(e.args[0].id)
            return v is not None and (v.span is not None or v.type.kind in ("list", "array"))
        if isinstance(e, A.Subscript) and e.kw is None and len(e.index) == 1 and isinstance(e.index[0], A.Slice) \
                and not e.index[0].stepped:
            if self.is_span_expr(e.value, ctx):
                return True
            if isinstance(e.value, A.Name):
                v = ctx.lookup(e.value.id)
                return v is not None and v.type.kind in ("list", "array")
            return False
        if isinstance(e, A.Call) and isinstance(e.func, A.Attribute) and e.func.attr == "unsafe_subspan":
            return self.is_span_expr(e.func.value, ctx)
        return False

    def span_of(self, e: A.Expr, ctx: Ctx) -> Optional[SpanRec]:
        """The window `e` denotes (a List/Array variable is the whole of it); bounds become obligations."""
        sp = e.span
        if isinstance(e, A.Name):
            v = ctx.lookup(e.id)
            if v is None:
                return None
            if v.span is not None:
                return v.span
            if v.type.kind in ("list", "array"):
                et = v.type.args[0]
                if not (et.is_int or et == BOOL or et == STRING):
                    raise err(sp, f"Spans of {et} (integer, Bool and String elements are modeled)")
                if e.id in ctx.freed:
                    raise err(sp, f"`{e.id}` was moved")
                if v.type.kind == "array":
                    n = f"{v.type.name}i64"
                else:
                    n = ctx.fresh("sn")
                    ref = v.rust if v.conv in ("read", "mut") else f"&{v.rust}"
                    ctx.pre.append((f"let {n}: i64 = mojo_vec_len({ref});", sp))
                return SpanRec(e.id, "0i64", n, v.mutable and v.conv not in ("read", "loopvar"), et, whole=True)
            return None
        if isinstance(e, A.Call) and isinstance(e.func, A.Attribute) and e.func.attr == "unsafe_as_bytes_mut" \
                and not e.args and not e.kwargs and isinstance(e.func.value, A.Name):
            # `s.unsafe_as_bytes_mut()`: a mutable Span over the String's bytes (the model's String is its bytes,
            # with no UTF-8 invariant, so any write keeps it a valid model value)
            v = ctx.lookup(e.func.value.id)
            if v is None or v.type != STRING:
                return None
            if not v.mutable or v.conv in ("read", "loopvar"):
                raise err(sp, f"`{e.func.value.id}.unsafe_as_bytes_mut()` of an immutable String")
            n = ctx.fresh("sn")
            ref = v.rust if v.conv in ("read", "mut") else f"&{v.rust}"
            ctx.pre.append((f"let {n}: i64 = mojo_vec_len(&{ref}.bytes);", sp))
            return SpanRec(e.func.value.id, "0i64", n, True, BYTE, whole=True)
        if isinstance(e, A.Call) and isinstance(e.func, A.Name) and ctx.lookup(e.func.id) is None \
                and not e.kwargs and all(self._effect_free(a) for a in e.args):
            decls = [g.decl for g in self.fns.get(e.func.id, [])] + list(self.generic_fns.get(e.func.id, []))
            pv = self.span_view_param(decls[0]) if len(decls) == 1 else None
            if pv is not None:
                i = [p.name for p in decls[0].params].index(pv)
                return self.span_of(e.args[i], ctx) if i < len(e.args) else None  # `view(xs)`: the span of xs
        if isinstance(e, A.Call) and isinstance(e.func, A.Name) and e.func.id == "Span" and ctx.lookup("Span") is None:
            if len(e.args) != 1 or e.kwargs:
                raise err(sp, "Span(x) takes one List, Array or Span")
            r = self.span_of(e.args[0], ctx)
            if r is None:
                raise err(sp, "Span(x) of a List, Array or Span variable")
            return r
        if isinstance(e, A.Call) and isinstance(e.func, A.Name) and e.func.id == "iter" and ctx.lookup("iter") is None:
            # `iter(xs)`: an iterator over the elements; modeled as a read-only window (iterate it with `for`)
            if len(e.args) != 1 or e.kwargs:
                raise err(sp, "iter(x) takes one List, Array or Span")
            r = self.span_of(e.args[0], ctx)
            if r is None:
                raise err(sp, "iter(x) of a List, Array or Span variable")
            return replace(r, mut=False)
        if isinstance(e, A.Subscript) and e.kw is None and len(e.index) == 1 and isinstance(e.index[0], A.Slice) \
                and not e.index[0].stepped:
            r = self.span_of(e.value, ctx)
            if r is None:
                return None
            sl = e.index[0]
            return self.sub_span(r, sl.lo, sl.hi, None, ctx, sp)
        if isinstance(e, A.Call) and isinstance(e.func, A.Attribute) and e.func.attr == "unsafe_subspan":
            r = self.span_of(e.func.value, ctx)
            if r is None:
                return None
            kw = dict(e.kwargs)
            pos = list(e.args)
            off_e = kw.pop("offset", pos.pop(0) if pos else None)
            len_e = kw.pop("length", pos.pop(0) if pos else None)
            if off_e is None or len_e is None or kw or pos:
                raise err(sp, "unsafe_subspan(offset=, length=)")
            # Mojo does not check the bounds (undefined behavior): the window must lie inside the span
            return self.sub_span(r, off_e, None, len_e, ctx, sp)
        return None

    @staticmethod
    def span_getter(r: "SpanRec") -> str:
        return "m2v_span_get_str" if r.et == STRING else "m2v_span_get"  # (String elements are copied out)

    @staticmethod
    def span_view_param(d: A.FuncDef) -> Optional[str]:
        """The parameter a `-> Span[...]` function returns the span of (`return Span(xs)` / `return xs`), or None."""
        if d.ret is None or d.ret.name != "Span":
            return None
        body = [st for st in d.body if not isinstance(st, A.SpecStmt)]
        rv = body[0].value if len(body) == 1 and isinstance(body[0], A.Return) else None
        if isinstance(rv, A.Call) and isinstance(rv.func, A.Name) and rv.func.id == "Span" and len(rv.args) == 1:
            rv = rv.args[0]
        return rv.id if isinstance(rv, A.Name) and rv.id in [p.name for p in d.params] else None

    def span_int(self, x: A.Expr, ctx: Ctx) -> str:
        code, t = self.expr(x, ctx, want=INT)
        if t == INT:
            return code
        if t.is_int:
            # other integer types index too; a u64 beyond Int.MAX wraps negative and fails the window check
            return f"(({code}) as i64)"
        raise err(x.span, f"Span bounds and indices are integers, got {t}")

    def sub_span(self, r: SpanRec, lo: Optional[A.Expr], hi: Optional[A.Expr], length: Optional[A.Expr], ctx: Ctx,
                 sp: Span) -> SpanRec:
        a, b, o, n = ctx.fresh("sa"), ctx.fresh("sb"), ctx.fresh("so"), ctx.fresh("sl")
        # (evaluate each bound before appending: evaluation may replace `ctx.pre`)
        lo_c = self.span_int(lo, ctx) if lo is not None else "0i64"
        ctx.pre.append((f"let {a}: i64 = {lo_c};", sp))
        if length is not None:
            ln = self.span_int(length, ctx)
            ctx.pre.append((f"let {b}: i64 = if {ln} >= 0 && {a} <= {r.len} - {ln} {{ {a} + {ln} }} else {{ -1i64 }};", sp))
        else:
            hi_c = self.span_int(hi, ctx) if hi is not None else r.len
            ctx.pre.append((f"let {b}: i64 = {hi_c};", sp))
        # Mojo aborts unless 0 <= a <= b <= len (bounds are not clamped; negative bounds abort too)
        ctx.pre.append((f"let {n}: i64 = m2v_span_sub({r.len}, {a}, {b});", sp))
        ctx.pre.append((f"let {o}: i64 = {r.off} + {a};", sp))
        return SpanRec(r.base, o, n, r.mut, r.et)

    def span_base_exec(self, r: SpanRec, ctx: Ctx, mut: bool, sp: Span) -> str:
        v = ctx.lookup(r.base)
        assert v is not None
        if mut and not r.mut:
            raise err(sp, "writing through an immutable Span (its base is not mutable)")
        t = v.type
        if t.kind == "list":
            return f"{v.rust}.as_mut_slice()" if mut else f"{v.rust}.as_slice()"
        if t == STRING:
            return f"{v.rust}.bytes.as_mut_slice()" if mut else f"{v.rust}.bytes.as_slice()"
        if t.kind == "array":
            if v.conv == "mut":
                return f"&mut *{v.rust}" if mut else f"&*{v.rust}"
            if v.conv == "read" and not self.is_copy_type(t):
                return v.rust
            return f"&mut {v.rust}" if mut else f"&{v.rust}"
        assert t.kind == "span"
        if mut:
            return f"&mut *{v.rust}"
        return v.rust if v.conv == "read" else f"&*{v.rust}"

    def span_base_view(self, r: SpanRec, ctx: Ctx, sp: Span) -> str:
        v = ctx.lookup(r.base)
        assert v is not None
        if v.type.kind == "span":
            inner = v.rust
            if v.conv == "mut" and ctx.spec_clause == "ensures":
                inner = f"final({v.rust})"
            elif v.conv == "mut" and ctx.spec_clause == "ensures_old":
                inner = f"old({v.rust})"
            return f"{inner}@"
        code, _ = self.expr(A.Name(sp, r.base), ctx)
        return code

    def span_view(self, r: SpanRec, ctx: Ctx, sp: Span) -> str:
        if r.whole:
            return self.span_base_view(r, ctx, sp)
        return f"span_view({self.span_base_view(r, ctx, sp)}, {r.off}, {r.len})"

    def span_get(self, r: SpanRec, i: A.Expr, ctx: Ctx, sp: Span) -> tuple[str, RType]:
        ic = self.span_int(i, ctx)
        return f"{self.span_getter(r)}({self.span_base_exec(r, ctx, False, sp)}, {r.off}, {r.len}, {ic})", r.et

    def span_method(self, f: A.Attribute, e: A.Call, ctx: Ctx) -> tuple[str, RType]:
        sp = e.span
        r = self.span_of(f.value, ctx)
        assert r is not None
        a = f.attr
        if a in ("unsafe_get", "__getitem__") and len(e.args) == 1 and not e.kwargs:
            return self.span_get(r, e.args[0], ctx, sp)  # unchecked in Mojo: the index must be in the window
        if a == "copy_from" and len(e.args) == 1 and not e.kwargs:
            src = self.span_of(e.args[0], ctx)
            if src is None:
                raise err(sp, "copy_from(a List, Array or Span)")
            if src.base == r.base:
                raise err(sp, "copy_from between spans of the same list (Mojo rejects the aliasing)")
            if src.et != r.et:
                raise err(sp, f"copy_from of {src.et} into {r.et}")
            return (f"m2v_span_copy_from({self.span_base_exec(r, ctx, True, sp)}, {r.off}, {r.len}, "
                    f"{self.span_base_exec(src, ctx, False, sp)}, {src.off}, {src.len})"), UNIT
        if a == "reverse" and not e.args and not e.kwargs:
            # observed (Mojo 1.2.0, tests/facts/p5b_span_reverse.mojo): Span.reverse() misorders spans whose
            # length is 1 or 2 mod 4 (from 2 on), so no faithful specification exists; List.reverse() is correct
            raise err(sp, "Span.reverse() is rejected: Mojo 1.2's implementation misorders lengths 2, 5, 6, 9, 10, ... "
                          "(observed); reverse the List or swap elements explicitly")
        if a == "fill" and len(e.args) == 1 and not e.kwargs:
            vc, vt = self.expr(e.args[0], ctx, want=r.et)
            if vt != r.et:
                raise err(sp, f"fill({vt}) on a Span of {r.et}")
            return f"m2v_span_fill({self.span_base_exec(r, ctx, True, sp)}, {r.off}, {r.len}, {vc})", UNIT
        if a in ("__eq__", "__ne__") and len(e.args) == 1 and not e.kwargs:
            return self.span_compare(A.Compare(sp, f.value, ["==" if a == "__eq__" else "!="], [e.args[0]]), ctx)
        raise err(sp, f"Span.{a} is not modeled")

    def span_compare(self, e: A.Compare, ctx: Ctx) -> tuple[str, RType]:
        op = e.ops[0]
        ra, rb = self.span_of(e.left, ctx), self.span_of(e.comparators[0], ctx)
        if ra is None or rb is None or ra.et != rb.et:
            raise err(e.span, f"`{op}` between a Span and something that is not a List/Array/Span of the same type")
        h = self.simd_helper(spans_rs.win_eq(ra.et.rust()))
        code = (f"{h}({self.span_base_exec(ra, ctx, False, e.span)}, {ra.off}, {ra.len}, "
                f"{self.span_base_exec(rb, ctx, False, e.span)}, {rb.off}, {rb.len})")
        return (code if op == "==" else f"!{code}"), BOOL

    def span_contains(self, e: A.Compare, ctx: Ctx) -> tuple[str, RType]:
        r = self.span_of(e.comparators[0], ctx)
        assert r is not None
        xc, xt = self.expr(e.left, ctx, want=r.et)
        if xt != r.et:
            raise err(e.span, f"`in` of {xt} in a Span of {r.et}")
        h = self.simd_helper(spans_rs.win_contains(r.et.rust()))
        code = f"{h}({self.span_base_exec(r, ctx, False, e.span)}, {r.off}, {r.len}, {xc})"
        return (f"!{code}" if e.ops[0] == "not in" else code), BOOL

    def for_span(self, s: A.For, ctx: Ctx) -> None:
        """`for x in s`: an index loop over the window (`x` is a copy of each element)."""
        sp = s.span
        if s.target_kind == "ref":
            raise err(sp, "`for ref` over a Span (write through `s[i]`)")
        r = self.span_of(s.iter, ctx)
        assert r is not None
        h, k = ctx.fresh("spn"), ctx.fresh("spk")
        ctx.declare(h, Var(h, RType("span", "mut" if r.mut else "imm", (r.et,)), "span", mutable=False, span=r))
        body: list[A.Stmt] = [A.VarDecl(sp, s.target, None, A.Subscript(sp, A.Name(sp, h), [A.Name(sp, k)]))]
        rng = A.Call(sp, A.Name(sp, "range"), [A.Call(sp, A.Name(sp, "len"), [A.Name(sp, h)], [])], [])
        loop = A.For(sp, k, rng, body + list(s.body), s.orelse, s.specs, "plain")
        setattr(loop, "span_index", True)
        self.for_stmt(loop, ctx)

    def span_decl(self, s: A.VarDecl, ctx: Ctx, imm: bool = False) -> None:
        """`var sub = xs[a:b]` (or `Span(xs)`, `s[a:b]`, `s.unsafe_subspan(...)`): a window over the base variable.
        The base cannot change its length while the span is in scope (Mojo invalidates the span), so a List
        root is frozen for direct mutation; writes go through the span."""
        r = self.span_of(s.value, ctx)
        assert r is not None
        if imm:
            r = replace(r, mut=False)
        ctx.declare(s.name, Var(rname(s.name), RType("span", "mut" if r.mut else "imm", (r.et,)), "span",
                                mutable=False, span=r))
        root = ctx.lookup(r.base)
        if root is not None and root.type.kind != "span" and r.base not in ctx.frozen:
            ctx.frozen.add(r.base)
            ctx.ref_frozen[-1].append(r.base)
        pending, ctx.pre = ctx.pre, []
        for t, psp in pending:
            self.line(t, psp)

    def region_len_invariants(self, ctx: Ctx, sp: Span) -> list[str]:
        """Loops keep every region's length and initialized slots (writes only set slots); Verus would havoc them."""
        out = []
        seen = set()
        for scope in reversed(ctx.scopes):
            for name, v in scope.items():
                if v.type.kind == "region" and v.rust not in seen and name not in ctx.freed:
                    seen.add(v.rust)
                    g = ctx.fresh("rsnap")
                    self.line(f"let ghost {g} = {v.rust}@;", sp)
                    out.append(f"region_grows({g}, {v.rust}@)")
        # every Span in scope stays inside its base (span writes keep the base length; List roots are frozen)
        spans = set()
        for scope in reversed(ctx.scopes):
            for name, v in scope.items():
                r = v.span
                if r is not None and (r.base, r.off, r.len) not in spans:
                    b = ctx.lookup(r.base)
                    if b is None:
                        continue
                    spans.add((r.base, r.off, r.len))
                    out.append(f"span_ok({b.rust}@.len() as int, {r.off}, {r.len})")
        # a base written through spans keeps its length; a mutable Span argument keeps everything outside its window
        bases = set()
        for scope in reversed(ctx.scopes):
            for name, v in scope.items():
                r = v.span
                if r is None or not r.mut or r.base in bases:
                    continue
                b = ctx.lookup(r.base)
                if b is None:
                    continue
                bases.add(r.base)
                g = ctx.fresh("bsnap")
                self.line(f"let ghost {g} = {b.rust}@;", sp)
                out.append(f"{b.rust}@.len() == {g}.len()")
                if b.type.kind == "span" and b.span is not None:
                    o, n = b.span.off, b.span.len
                    out.append(f"forall|m2v_j: int| 0 <= m2v_j < {g}.len() && !({o} <= m2v_j < {o} + {n}) ==> "
                               f"#[trigger] {b.rust}@[m2v_j] == {g}[m2v_j]")
        return out

    def simd_helper(self, gen: tuple[str, str]) -> str:
        name, code = gen
        self.simd_fns.setdefault(name, code)
        return name

    def variant_type(self, members: list[RType], sp: Span) -> RType:
        """`Variant[A, B, ...]` is a generated enum `Variant_A_B { V0(A), V1(B) }` (one per instantiation)."""
        if not members:
            raise err(sp, "Variant needs at least one type")
        if len(set(members)) != len(members):
            raise err(sp, "Variant with a repeated member type (isa/[T] would only see the first)")
        for m in members:
            if m.kind in ("specint", "specnat", "seq", "map", "sset", "error", "unit"):
                raise err(sp, f"Variant member {m}")
        name = "Variant_" + "__".join(binding_key(m) for m in members)
        self.variants[name] = tuple(members)
        return RType("variant", name, tuple(members))

    def variant_index(self, vt: RType, te: Union[A.Expr, A.TypeRef], sp: Span) -> int:
        t = self.resolve_type(te if isinstance(te, A.TypeRef) else self.type_from_expr(te))
        if t not in vt.args:
            raise err(sp, f"{t} is not a member of {vt}")
        return vt.args.index(t)

    def variant_eq_ok(self, t: RType) -> bool:
        """Executable `==` uses the derived (Structural) equality, available when every member is a primitive."""
        return all(m.is_int or m == BOOL for m in t.args)

    def emit_variant(self, name: str) -> None:
        members = self.variants[name]
        vt = RType("variant", name, members)
        copy = self.is_copy_type(vt)
        derives = (["PartialEq", "Eq", "Structural"] if self.variant_eq_ok(vt) else []) + (["Clone", "Copy"] if copy else [])
        if derives:
            self.line(f"#[derive({', '.join(derives)})]")
        self.line(f"pub enum {name} {{ " + ", ".join(f"V{k}({m.rust()})" for k, m in enumerate(members)) + " }")
        self.line("")
        self.line(f"impl {name} {{")
        self.indent += 1
        for k, m in enumerate(members):
            # `v[T]`: Mojo aborts unless T is active, so Verus must prove it is.
            byval = self.is_copy_type(m)
            self.line(f"pub fn get_{k}(&self) -> (r: {m.rust() if byval else '&' + m.rust()})")
            self.line(f"    requires *self is V{k},")
            self.line(f"    ensures {'r' if byval else '*r'} == self->V{k}_0,")
            self.line("{")
            self.line(f"    match self {{ {name}::V{k}(x) => {'*x' if byval else 'x'}, _ => unreached() }}")
            self.line("}")
            if byval:
                for i, mi in enumerate(members):
                    self.line(f"pub fn replace_{i}_{k}(&mut self, x: {mi.rust()}) -> (r: {m.rust()})")
                    self.line(f"    requires *self is V{k},")
                    self.line(f"    ensures *final(self) == {name}::V{i}(x), r == old(self)->V{k}_0,")
                    self.line("{")
                    self.line(f"    let r = match self {{ {name}::V{k}(y) => *y, _ => unreached() }};")
                    self.line(f"    *self = {name}::V{i}(x);")
                    self.line("    r")
                    self.line("}")
        if not copy and all(self._copyable_field(m) for m in members):
            arms = " ".join(f"{name}::V{k}(a) => other is V{k} && {self.same_expr(m, '*a' if self.is_copy_type(m) else 'a', f'other->V{k}_0')},"
                            for k, m in enumerate(members))
            self.line("pub open spec fn m2v_same(&self, other: &Self) -> bool {")
            self.line(f"    match self {{ {arms} }}")
            self.line("}")
            self.line("pub fn m2v_copy(&self) -> (r: Self)")
            self.line("    ensures r.m2v_same(self),")
            self.line("{")
            arms = " ".join(f"{name}::V{k}(a) => {name}::V{k}({self.copy_expr(m, '(*a)')}),"
                            for k, m in enumerate(members))
            self.line(f"    match self {{ {arms} }}")
            self.line("}")
        self.indent -= 1
        self.line("}")
        self.line("")

    def type_struct(self, name: str) -> Optional[StructInfo]:
        """The struct a type name denotes: `Self`, a struct, or a type parameter bound to a struct."""
        if self.cur is not None and self.cur.lookup(name) is not None:
            return None
        if name == "Self" and self.cur_struct:
            return self.structs[self.cur_struct]
        b = self.tenv.get(name)
        if isinstance(b, RType):
            return self.structs[b.name] if b.kind == "struct" else None
        if name in self.type_aliases:
            t = self.resolve_type(self.type_aliases[name])
            return self.structs[t.name] if t.kind == "struct" else None
        return self.structs.get(name)

    def member_of(self, base: str, attr: str) -> Optional[Binding]:
        """`T.Unit` / `Self.SCALE`: an associated comptime member of a struct type."""
        info = self.type_struct(base)
        if info is None:
            return None
        if attr not in info.comptimes and any(m.name == attr for m in info.decl.metaparams):
            return info.tenv.get(attr)  # `Self.num_cols`: a parameter of an instantiated struct
        return info.comptimes.get(attr)

    def struct_comptimes(self, info: StructInfo) -> None:
        """Evaluate a struct's comptime members and check them against its traits' requirements."""
        d = info.decl
        for name, value in d.comptimes:
            if self._is_type_expr(value) or (isinstance(value, A.Attribute) and isinstance(value.value, A.Name)
                                            and isinstance(self.member_of(value.value.id, value.attr), RType)):
                info.comptimes[name] = self.resolve_type(self.type_from_expr(value))
            else:
                try:
                    info.comptimes[name] = self.const_eval(value)
                except TranslateError:
                    if d.metaparams:
                        raise  # the value could depend on the parameters: not substituted outside them
                    # a struct, List, String... value (`comptime NEGATIVE = Sentiment(0)`): substituted at each
                    # use, if pure (`expr_const`)
                    key = f"{info.name}.{name}"
                    self.expr_consts[key] = (None, value)
                    info.comptimes[name] = LocalExprConst(key)
        for tname in self.trait_closure(sorted(info.traits)):
            for req in self.traits[tname].comptimes:
                if req.name not in info.comptimes:
                    if req.value is None:
                        raise err(d.span, f"`{info.name}` does not define `comptime {req.name}` required by `{tname}`")
                    try:
                        info.comptimes[req.name] = self.const_eval(req.value)
                    except TranslateError:
                        if req.type is None or req.type.name in self.traits or self._is_type_expr(req.value):
                            raise
                        # a default of another value type (`comptime tol: Float64 = 0.05`): substituted at each use
                        key = f"{info.name}.{req.name}"
                        self.expr_consts[key] = (req.type, req.value)
                        info.comptimes[req.name] = LocalExprConst(key)
                got = info.comptimes[req.name]
                kind = req.type
                if kind is None:
                    continue  # a defaulted member without a declared type (`comptime w = bit_width_of[...]()`)
                if isinstance(got, LocalExprConst) and kind.name not in self.traits \
                        and not (kind.name in ("Int", "Bool") or kind.name in INT_TYPES):
                    continue  # a value of a non-integer type (checked where it is substituted)
                if kind.name in ("Int", "Bool") or kind.name in INT_TYPES:
                    if isinstance(got, (RType, LocalExprConst)) or (kind.name == "Bool") != isinstance(got, bool):
                        raise err(d.span, f"`{info.name}.{req.name}` must be a {kind.name} value (trait `{tname}`)")
                elif not isinstance(got, RType):
                    raise err(d.span, f"`{info.name}.{req.name}` must be a type (trait `{tname}`)")
                else:
                    self.check_bound(got, kind, d.span)

    def is_copy_type(self, t: RType) -> bool:
        """Rust `Copy` (so values can be duplicated freely)."""
        if t.trivial:
            return True
        if t.kind == "struct":
            return self.structs[t.name].is_copy
        if t.kind == "array":
            return self.is_copy_type(t.args[0])
        if t.kind == "variant":
            return all(self.is_copy_type(m) for m in t.args)
        return False
