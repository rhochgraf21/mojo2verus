"""Emitter mixin: Expressions, and fixed-width spec values (bit vectors)."""

from __future__ import annotations

import re
from dataclasses import replace
from typing import Optional

from .. import apilog, ast as A
from ..parse import Span
from ..types import BOOL, INT, INT_TYPES, SPECINT, SPECNAT, SSTR, STRING, UNIT, RType, int_type, seq_of
from .. import simd_rs
from .common import (BIN_ARITH, BIN_BITS, Ctx, FloatConst, FnRef, LocalExprConst, PRELUDE_DIV, SimdConst, StrConst,
                     TranslateError, TypedInt, Var, _strip_as_int, const_rs, err, rname)


class ExpressionsMixin:
    # ------------------------------------------------------------- expressions

    def cond(self, e: A.Expr, ctx: Ctx) -> str:
        pt = self.peek_type(e, ctx)
        if pt is not None and pt.kind == "struct" and pt.name in self.structs \
                and "__bool__" in self.structs[pt.name].methods:
            e = A.Call(e.span, A.Attribute(e.span, e, "__bool__"), [])  # Boolable: `if s:` / `Bool(s)`
        code, t = self.expr(e, ctx)
        return self.truthy(code, t, e.span, ctx)

    def truthy(self, code: str, t: RType, span: Span, ctx: Ctx) -> str:
        """Mojo truthiness (P14)."""
        if t == BOOL:
            return code
        if t.is_integral:
            return f"({code} != 0)"
        if t.kind in ("list", "array"):
            return f"({code}.len() != 0)"
        if t.kind in ("seq", "dict", "set", "map", "sset"):
            return f"({code}.len() != 0)"
        if t.kind == "optional":
            return f"({code} is Some)" if ctx.in_spec else f"({code}.is_some())"
        if t.kind == "sstr":
            return f"({code}.len() != 0)"
        if t.kind == "string":
            return f"({code}.bytes.len() != 0)"
        raise err(span, f"`{t}` has no truth value")

    def expr(self, e: A.Expr, ctx: Ctx, want: Optional[RType] = None, consume: bool = False) -> tuple[str, RType]:
        if want is not None and want.kind == "struct" and not ctx.in_spec:
            conv = self.implicit_conversion(e, want, ctx)
            if conv is not None:
                return conv
        if ctx.bv and ctx.in_spec and not self._bv_form(e):
            saved_bv, ctx.bv = ctx.bv, 0  # calls, quantifiers, ...: ordinary (mathematical) spec values
            try:
                code, t = self.expr(e, ctx, want, consume)
            finally:
                ctx.bv = saved_bv
            ft = self.fixed_type(e, ctx) if t == SPECINT else None
            inner = _strip_as_int(code) if ft is not None else None
            return (inner, ft) if inner is not None else (code, t)  # type: ignore[return-value]
        if want is not None and want.kind == "optional" and not ctx.in_spec and isinstance(e, (A.BinOp, A.UnaryOp)):
            # `var o: Optional[Int] = x * 2`: the operands get the element type, then the implicit wrap
            code, t = self.expr_inner(e, ctx, want.args[0], consume)
            if t == want.args[0]:
                return f"Some({code})", want
            return code, t
        if want is not None and want.kind == "thinfn" and not ctx.in_spec and isinstance(e, (A.Lambda, A.Name)):
            tv = self.thin_value(e, want, ctx)
            if tv is not None:
                return tv
        if isinstance(e, A.Attribute) and isinstance(e.value, A.Name) and e.value.id == "Bool" \
                and e.attr in ("MAX", "MIN") and ctx.lookup("Bool") is None:
            return ("true" if e.attr == "MAX" else "false"), BOOL
        if isinstance(e, A.Attribute) and isinstance(e.value, A.Name) and e.value.id == "DType" \
                and ctx.lookup("DType") is None and self.dtype_code(e.attr) is not None:
            c = self.dtype_code(e.attr)
            return (f"{c}int", SPECINT) if ctx.in_spec and want is not None and want.is_spec_int \
                else (f"{c}u8", RType("dtype"))  # a DType value
        if isinstance(e, A.Transfer) and ctx.dlive and not ctx.in_spec:
            self.dl_moved(e, ctx)
        code, t = self.expr_inner(e, ctx, want, consume)
        if apilog.LOG and not self._peeking and isinstance(e, (A.BinOp, A.Subscript, A.Compare, A.Attribute,
                                                               A.UnaryOp)):
            self.log_expr(e, ctx, t)
        if isinstance(e, (A.Call, A.BinOp, A.UnaryOp)) and not ctx.in_spec and not self._peeking \
                and ctx.mode == "exec" and self.has_dtor(t) and (e.span.line, e.span.col) not in self._dl_accounted:
            raise err(e.span, f"a temporary {t} (a value with a destructor) here: its destruction point is not "
                              "modeled")
        if want is not None and want.kind == "cells" and t.kind == "region" and not ctx.in_spec:
            return code, want  # `self.f = alloc(...)`: the struct owns the fresh region
        if want is not None and want.kind == "raw" and t.kind == "region" and not ctx.in_spec:
            return self.raw_adopt(e, code, t, ctx), want  # an Allocation stored where untracked memory is expected
        if ctx.bv and ctx.in_spec and t == SPECINT:
            ft = self.fixed_type(e, ctx)
            inner = _strip_as_int(code)
            if ft is not None and inner is not None:
                return inner, ft
        if t.kind == "coro" and not ctx.allow_coro:
            raise err(e.span, "a coroutine can only be bound with `var`, awaited, or given to a task API")
        if want is not None and want.kind == "variant" and t != want:
            return self.variant_wrap(code, t, want, ctx, e.span)
        # Implicit Optional construction: `var o: Optional[Int] = 5`.
        if want is not None and want.kind == "optional" and t != want:
            inner = want.args[0]
            if t == inner and not ctx.in_spec and not consume and isinstance(e, A.Name) and not self.is_copy_type(t):
                code, t = self.expr_inner(e, ctx, inner, True)  # the wrapped value is owned (a copy of a borrow)
            if t == inner or (ctx.in_spec and t.is_integral and inner.is_integral):
                return f"Some({code})", want
        return code, t

    def variant_wrap(self, code: str, t: RType, vt: RType, ctx: Ctx, sp: Span) -> tuple[str, RType]:
        """Variant's `@implicit` constructor from a member value."""
        if t in vt.args:
            return f"{vt.name}::V{vt.args.index(t)}({code})", vt
        if ctx.in_spec and t.is_integral:
            ints = [m for m in vt.args if m.is_int]
            if len(ints) == 1:
                return f"{vt.name}::V{vt.args.index(ints[0])}(({code}) as {ints[0].rust()})", vt
        raise err(sp, f"{t} is not a member of {vt}")

    def implicit_conversion(self, e: A.Expr, want: RType, ctx: Ctx) -> Optional[tuple[str, RType]]:
        """`@implicit def __init__(out self, v: T)` converts a T where the struct is expected."""
        info = self.structs.get(want.name)
        if info is None:
            return None
        cands = [g for g in info.inits if "implicit" in g.decl.other_decorators and len(g.params) == 1]
        if not cands:
            return None
        saved_pre, saved_tmp, saved_pend = list(ctx.pre), ctx.tmp, dict(ctx.pending)
        try:
            _, t = self.expr_inner(e, ctx, None, False)
        except TranslateError:
            return None
        finally:
            ctx.pre, ctx.tmp, ctx.pending = saved_pre, saved_tmp, saved_pend
        if t == want:
            return None
        for g in cands:
            pt = g.params[0].type
            if t == pt or (isinstance(e, A.IntLit) and pt.is_int):
                return self.user_call(g, [e], [], ctx, e.span)
        return None

    def expr_inner(self, e: A.Expr, ctx: Ctx, want: Optional[RType], consume: bool) -> tuple[str, RType]:
        sp = e.span
        if want is not None and want.kind == "optional":
            want_inner = want.args[0]
            if not isinstance(e, (A.NoneLit,)):
                # try the payload type first so literals get the right integer type
                if isinstance(e, A.IntLit):
                    want = want_inner
        if isinstance(e, A.IntLit) and want is not None and want.kind == "float" and not ctx.in_spec:
            return self.float_lit(A.FloatLit(sp, str(e.value)), want, ctx)  # `var c: Float32 = 42`
        if isinstance(e, A.IntLit):
            return self.int_lit(e.value, want, ctx, sp)
        if isinstance(e, A.BoolLit):
            return ("true" if e.value else "false"), BOOL
        if isinstance(e, A.StrLit):
            return self.str_lit(e.value, ctx)
        if isinstance(e, A.FloatLit):
            return self.float_lit(e, want, ctx)
        if isinstance(e, A.Name):
            return self.name(e, ctx, consume, want)
        if isinstance(e, A.UnaryOp):
            return self.unary(e, ctx, want)
        if isinstance(e, A.BinOp):
            return self.binop(e, ctx, want)
        if isinstance(e, A.Compare):
            return self.compare(e, ctx)
        if isinstance(e, A.BoolOp):
            op = "&&" if e.op == "and" else "||"
            parts = [self.cond(e.values[0], ctx)]
            ctx.no_hoist += 1
            try:
                parts += [self.cond(v, ctx) for v in e.values[1:]]
            finally:
                ctx.no_hoist -= 1
            return "(" + f" {op} ".join(parts) + ")", BOOL
        if isinstance(e, A.IfExp):
            c = self.cond(e.test, ctx)
            ctx.no_hoist += 1
            try:
                a, ta = self.expr(e.body, ctx, want, consume)
                b, tb = self.expr(e.orelse, ctx, want or ta, consume)
                if ta != tb:
                    if isinstance(e.body, A.IntLit):
                        a, ta = self.expr(e.body, ctx, tb)
                    elif not (ctx.in_spec and ta.is_integral and tb.is_integral):
                        raise err(sp, f"conditional branches have different types {ta} and {tb}")
                    else:  # spec: join at `int`
                        if ta.is_int or ta == SPECNAT:
                            a = f"({a} as int)"
                        if tb.is_int or tb == SPECNAT:
                            b = f"({b} as int)"
                        ta = SPECINT
            finally:
                ctx.no_hoist -= 1
            return f"(if {c} {{ {a} }} else {{ {b} }})", ta
        if isinstance(e, A.Await):
            return self.await_expr(e, ctx)
        if isinstance(e, A.DictLit):
            return self.dict_lit(e, ctx, want)
        if isinstance(e, A.DictComp) and not ctx.in_spec:
            return self.exec_comp(A.Comp(e.span, "dict", e.key, e.comp.elt, [(e.comp.var, e.comp.iter, e.comp.cond)]),
                                  ctx, want)
        if isinstance(e, A.DictComp):
            return self.dict_comp(e, ctx)
        if isinstance(e, A.Comp):
            return self.exec_comp(e, ctx, want)
        if isinstance(e, A.NamedExpr) and e.place is not None:
            if ctx.in_spec or ctx.mode != "exec":
                raise err(e.span, "walrus `:=` in a specification")
            if not self._effect_free(e.place):
                raise err(e.span, "walrus to a place whose path has effects (it is read again)")
            pt_ = self.peek_type(e.place, ctx)
            if pt_ is None or not self.is_copy_type(pt_):
                raise err(e.span, "walrus `:=` on a place of a non-copyable type")
            lines = self.capture(lambda: self.stmt(A.Assign(e.span, e.place, e.value), ctx))
            read, rt_ = self.expr(e.place, ctx)
            return "{\n" + "\n".join(lines) + "\n" + read + "\n}", rt_
        if isinstance(e, A.NamedExpr):
            v = ctx.lookup(e.target)
            if ctx.in_spec or ctx.mode != "exec":
                raise err(e.span, "walrus `:=` in a specification")
            if v is None or v.conv not in ("local", "var"):
                raise err(e.span, f"walrus target `{e.target}` must be a local variable declared before")
            if not self.is_copy_type(v.type) and v.type != STRING:
                raise err(e.span, f"walrus `:=` on a value of type {v.type} (copyable values and Strings)")
            # Rust block expression: the assignment (as a statement, with its checks), then the variable's value;
            # evaluated exactly where Mojo evaluates the walrus
            lines = self.capture(lambda: self.stmt(A.Assign(e.span, A.Name(e.span, e.target), e.value), ctx))
            read, _ = self.expr(A.Name(e.span, e.target), ctx)
            if v.type == STRING:
                read = f"{read}.m2v_copy()"  # (the variable keeps its value; copies are not observable)
            return "{\n" + "\n".join(lines) + "\n" + read + "\n}", v.type
        if isinstance(e, A.ImplicitMember):
            if want is None or want.kind != "struct" or want.name not in self.structs \
                    or self.structs[want.name].decl.metaparams:
                raise err(e.span, f"`.{e.attr}`: the expected type must be a known non-generic struct")
            return self.expr(A.Attribute(e.span, A.Name(e.span, want.name), e.attr), ctx, want, consume)
        if isinstance(e, A.InitList) or (isinstance(e, A.SetLit) and want is not None and want.kind == "struct"):
            return self.init_list(e, ctx, want)
        if isinstance(e, A.SetLit) and not ctx.in_spec and e.elts:
            # `{a, b, c}` in executable code: a Set built by inserting the elements in order
            et = want.args[0] if want is not None and want.kind == "set" else None
            codes = []
            for x in e.elts:
                c, t = self.expr(x, ctx, want=et, consume=True)
                if et is None:
                    et = t
                elif t != et:
                    raise err(x.span, f"set element {t}, expected {et}")
                codes.append(c)
            assert et is not None
            nm = "String" if et == STRING else "Bool" if et == BOOL else et.name
            st = self.resolve_type(A.TypeRef("Set", [A.TypeRef(nm, [], sp)], sp))  # registers the key type
            tmp = ctx.fresh("st")
            ins = " ".join(f"let _ = {tmp}.insert({c});" for c in codes)
            return f"{{ let mut {tmp}: {st.rust()} = {st.rust().split('<')[0]}::new(); {ins} {tmp} }}", st
        if isinstance(e, A.SetLit):
            if not ctx.in_spec:
                raise err(sp, "set literals are spec values (construct a Set and add elements in executable code)")
            codes = [self.spec_coerce(x, ctx, SPECINT) for x in e.elts]
            return "Set::<int>::empty()" + "".join(f".insert({c})" for c in codes), RType("sset", "", (SPECINT,))
        if isinstance(e, A.Transfer):
            if ctx.in_spec:
                raise err(sp, "`^` in a spec")
            if isinstance(e.value, A.Attribute) and not ctx.no_hoist:
                ft = self.peek_type(e.value, ctx)
                empty = {"list": "Vec::new()", "string": "MString::empty()"}.get(ft.kind if ft is not None else "")
                if ft is not None and empty is not None:
                    # `x.f^`: a partial move. Mojo rejects any read of `x.f` until it is assigned again, so the
                    # empty value left in its place is never observed
                    lhs, lt = self.place(e.value, ctx)
                    tmp = ctx.fresh("mv")
                    ctx.pre.append((f"let mut {tmp}: {lt.rust()} = {empty};", sp))
                    ctx.pre.append((f"core::mem::swap(&mut {lhs}, &mut {tmp});", None))
                    return tmp, lt
            return self.expr(e.value, ctx, want, consume="move")  # type: ignore[arg-type]
        if isinstance(e, A.Call):
            return self.call(e, ctx, want)
        if isinstance(e, A.Attribute) and isinstance(e.value, A.Name) and e.value.id in ("String", "StringSlice",
                "StaticString") and ctx.lookup(e.value.id) is None and e.attr in self.string_constants():
            # `String.ASCII_LETTERS` and the like: the stdlib's comptime value, evaluated from its source
            return self.str_lit(self.string_constants()[e.attr], ctx)
        if isinstance(e, A.Attribute) and isinstance(e.value, A.Subscript) and isinstance(e.value.value, A.Name) \
                and e.value.value.id in ("SIMD", "Scalar") and e.attr in ("MAX", "MIN", "MAX_FINITE", "MIN_FINITE") \
                and ctx.lookup(e.value.value.id) is None:
            st_ = self.resolve_type(self.type_from_expr(e.value))
            if st_.is_int:
                # `SIMD[.int16, 1].MIN`: the scalar type's bound
                code = f"{st_.int_info.rust}::{e.attr.removesuffix('_FINITE')}"
                return (f"({code} as int)", SPECINT) if ctx.in_spec else (code, st_)
        if isinstance(e, A.Attribute) and isinstance(e.value, A.Name) and e.value.id in INT_TYPES \
                and ctx.lookup(e.value.id) is None:
            if e.attr not in ("MAX", "MIN", "MAX_FINITE", "MIN_FINITE"):
                raise err(sp, f"`{e.value.id}.{e.attr}`")
            it = int_type(e.value.id)
            code = f"{it.int_info.rust}::{e.attr.removesuffix('_FINITE')}"  # (an integer's finite bounds are its bounds)
            return (f"({code} as int)", SPECINT) if ctx.in_spec else (code, it)
        if isinstance(e, A.Attribute) and isinstance(e.value, A.Name) and ctx.lookup(e.value.id) is None \
                and e.value.id in self.structs and f"m2v_member_{e.attr}" in self.structs[e.value.id].methods:
            # an enum-like constant of an opaque stdlib type (`Level.INFO`): its opaque getter
            return self.expr(A.Call(e.span, A.Attribute(e.span, e.value, f"m2v_member_{e.attr}"), []), ctx, want)
        if isinstance(e, A.Attribute) and isinstance(e.value, A.Name) and ctx.lookup(e.value.id) is None:
            b = self.member_of(e.value.id, e.attr)
            if isinstance(b, LocalExprConst):
                return self.expr_const(b.key, ctx, want, sp)
            if isinstance(b, StrConst):
                return self.str_lit(b.value, ctx)
            if isinstance(b, bool):
                return ("true" if b else "false"), BOOL
            if isinstance(b, int) and not isinstance(b, RType):
                return self.int_lit(b, want, ctx, sp)
            if b is not None:
                raise err(sp, f"`{e.value.id}.{e.attr}` is a type")
        if isinstance(e, A.Attribute) and isinstance(e.value, A.Name) and e.value.id in ("Float64", "Float32") \
                and ctx.lookup(e.value.id) is None and not ctx.in_spec \
                and e.attr in ("MAX", "MIN", "MAX_FINITE", "MIN_FINITE"):
            # float bounds: MAX/MIN are the infinities, MAX_FINITE/MIN_FINITE the largest finite values
            r = "f64" if e.value.id == "Float64" else "f32"
            code = {"MAX": f"(1.0{r} / 0.0{r})", "MIN": f"(-1.0{r} / 0.0{r})", "MAX_FINITE": f"{r}::MAX",
                    "MIN_FINITE": f"{r}::MIN"}[e.attr]
            return code, RType("float", e.value.id)
        if isinstance(e, A.Attribute) and isinstance(e.value, A.Name) and e.value.id == "FloatLiteral" \
                and ctx.lookup("FloatLiteral") is None and not ctx.in_spec and e.attr in self.FLOAT_SPECIALS:
            ft = want if want is not None and want.kind == "float" else RType("float", "Float64")
            return f"({self.FLOAT_SPECIALS[e.attr]}{ft.rust()})", ft  # `FloatLiteral.infinity`: a special value
        if isinstance(e, A.Attribute) and isinstance(e.value, A.Subscript) and isinstance(e.value.value, A.Name) \
                and e.value.value.id in self.generic_structs and ctx.lookup(e.value.value.id) is None:
            # `CompTest[.int32].default_size`: a comptime member of an instantiated struct
            info = self.structs[self.instantiate_struct(e.value.value.id,
                                                         [self.type_from_expr(i) for i in e.value.index], sp)]
            b = info.comptimes.get(e.attr)
            if isinstance(b, bool):
                return ("true" if b else "false"), BOOL
            if isinstance(b, int) and not isinstance(b, RType):
                return self.int_lit(b, want, ctx, sp)
            if isinstance(b, LocalExprConst):
                return self.expr_const(b.key, ctx, want, sp)
            raise err(sp, f"`{e.value.value.id}[...].{e.attr}` is not a comptime value")
        if isinstance(e, A.Attribute) and not ctx.in_spec:
            st0 = self.peek_type(e.value, ctx)
            if st0 is not None and st0.kind == "struct" and st0.name in self.structs \
                    and e.attr in self.structs[st0.name].comptimes \
                    and e.attr not in dict(self.structs[st0.name].fields):
                b = self.structs[st0.name].comptimes[e.attr]  # `x.default_size` of an instance: the comptime member
                lit = None
                if isinstance(b, bool):
                    lit = ("true" if b else "false"), BOOL
                elif isinstance(b, int) and not isinstance(b, RType):
                    lit = self.int_lit(b, want, ctx, sp)
                if lit is not None:
                    if self._effect_free(e.value):
                        return lit
                    code, _ = self.expr(e.value, ctx)  # the instance is still evaluated (its effects run)
                    return f"{{ let _ = {code}; {lit[0]} }}", lit[1]
        if isinstance(e, A.Attribute) and e.attr == "length":
            st = self.static_simd_type(e.value, ctx)
            if st is not None:
                return self.int_lit(int(st.name) if st.kind == "simd" else 1, want if want is not None and want.is_int
                                    else None, ctx, sp)  # `v.length`: the SIMD width, a compile-time value
            if isinstance(e.value, (A.Name, A.Attribute)):
                at0 = self.peek_type(e.value, ctx)
                if at0 is not None and at0.kind == "array":
                    return self.int_lit(int(at0.name), want if want is not None and want.is_int else None, ctx, sp)
        if isinstance(e, A.Attribute) and not ctx.in_spec and self.opaque_types:
            ot_ = self.peek_type(e.value, ctx)
            if ot_ is not None and ot_.kind == "struct" and ot_.name in self.structs \
                    and any(m.name == f"m2v_field_{e.attr}" for m in self.structs[ot_.name].decl.methods) \
                    and not any(f == e.attr for f, _ in self.structs[ot_.name].fields):
                # a public field of an opaque stdlib struct: its opaque getter
                return self.expr(A.Call(sp, A.Attribute(sp, e.value, f"m2v_field_{e.attr}"), [], []), ctx, want)
        if isinstance(e, A.Attribute) and isinstance(e.value, A.Name) and e.value.id == "self" and not ctx.in_spec \
                and ctx.init is not None and not ctx.init.built and e.attr in ctx.init.assigned:
            ft = dict(ctx.init.fields)[e.attr]
            # a field already initialized in `__init__` (P26): its local (a non-trivial one is only borrowed or
            # copied by the consumer; a move out of it would leave the struct literal without it, which Rust rejects)
            return ctx.init.assigned[e.attr], ft
        if isinstance(e, A.Attribute) and e.attr == "mut" and isinstance(e.value, A.Call) \
                and isinstance(e.value.func, A.Name) and e.value.func.id == "origin_of" and len(e.value.args) == 1 \
                and ctx.lookup("origin_of") is None:
            ot_ = self.peek_type(e.value.args[0], ctx)
            if ot_ is not None and ot_.kind == "raw":
                return ("true" if ot_.name in ("mut", "mutro") else "false"), BOOL  # from the pointer's type
        if isinstance(e, A.Attribute) and not ctx.in_spec and self.raw_hooks:
            root_, path_ = e, []
            while isinstance(root_, A.Attribute):
                path_.append(root_.attr)
                root_ = root_.value
            if self.is_raw_deref(root_, ctx):
                # `p[].a.b`: a copy of that field of the value in untracked memory
                p_, k_, et_ = self.raw_cell(root_, ctx)
                ft_, fc_ = et_, ctx.fresh("rt")
                for a_ in reversed(path_):
                    if ft_.kind != "struct" or a_ not in dict(self.structs[ft_.name].fields):
                        raise err(e.span, f"`.{a_}` of {ft_} through an untracked pointer")
                    ft_ = dict(self.structs[ft_.name].fields)[a_]
                fld = fc_ + "".join(f".{rname(a_)}" for a_ in reversed(path_))
                copy_ = fld if self.is_copy_type(ft_) else self.copy_expr(ft_, fld)
                c_ = ctx.fresh("rc")
                if self.is_copy_type(et_):
                    # a copy of the value, then the field (a read: the heap is unchanged)
                    return (f"{{ let {fc_}: {et_.rust()} = m2v_raw_read::<{et_.rust()}>({p_}, {k_}, "
                            f"{self.heap(et_, False, ctx)}); {copy_} }}"), ft_
                hp_ = self.heap(et_, True, ctx)
                return (f"{{ let {fc_}: {et_.rust()} = m2v_raw_take::<{et_.rust()}>({p_}, {k_}, {hp_}); let {c_}: {ft_.rust()} = "
                        f"{copy_}; m2v_raw_put::<{et_.rust()}>({p_}, {k_}, {fc_}, {hp_}); {c_} }}"), ft_
        if isinstance(e, A.Attribute) and not ctx.in_spec and self.token_var(e.value, ctx) is not None:
            raise err(sp, f"`{e.attr}` of a ghost token in executable code (use it in a spec)")
        if isinstance(e, A.Attribute):
            base, bt = self.expr(e.value, ctx)
            if bt.kind == "token" and bt.name in self.tokens:
                ft = dict(self.tokens[bt.name].fields).get(e.attr)
                if ft is None:
                    raise err(sp, f"`{bt.name}` has no field `{e.attr}`")
                return f"{base}.{rname(e.attr)}", ft
            if bt.kind == "entry":
                # `for e in d.items()`: `e.key`, `e.value`
                if e.attr not in ("key", "value"):
                    raise err(sp, f"Dict entry has no `{e.attr}`")
                et = bt.args[0 if e.attr == "key" else 1]
                code = f"{base}.{0 if e.attr == 'key' else 1}"
                if ctx.in_spec and et.is_int:
                    return f"({code} as int)", SPECINT
                return code, et
            ft = self.field_type(bt, e.attr, sp)
            code = f"{base}.{rname(e.attr)}"
            if ft.kind == "token":
                if not ctx.in_spec:
                    raise err(sp, f"`{e.attr}` is ghost state: use it in specs or token operations")
                return f"{code}@", ft  # the tracked value
            if ctx.in_spec:
                if ft.is_int:
                    return f"({code} as int)", SPECINT
                if ft.kind in ("list", "array", "simd"):
                    return f"{code}@", seq_of(ft.args[0])
                if ft.kind == "string":
                    return f"{code}@", SSTR
                return code, ft
            if consume is True and ft.kind == "string":
                return f"{code}.m2v_copy()", ft
            if consume and not self.is_copy_type(ft):
                raise err(sp, "moving a non-trivial field out of a struct (use `.copy()`)")
            return code, ft
        if isinstance(e, A.Subscript):
            code, t = self.subscript(e, ctx)
            if consume is True and not ctx.in_spec and t.kind == "string" and not code.startswith("mstr_slice("):
                return f"{code}.m2v_copy()", t
            if consume and not ctx.in_spec and not self.is_copy_type(t) and t.kind not in ("tuple", "string") \
                    and not code.startswith("mojo_vec_strided("):  # a strided slice is a new List
                raise err(e.span, "moving a non-trivial element out of a collection (use `.copy()`)")
            return code, t
        if isinstance(e, A.ListComp):
            return self.list_comp(e, ctx, want)
        if isinstance(e, A.ListLit):
            if ctx.in_spec:
                return self.spec_seq_lit(e, ctx, want)
            if want is not None and want.kind == "list":
                return self.list_lit(e, ctx, want)
            return self.array_lit(e, ctx, want)
        if isinstance(e, A.TupleLit):
            return self.tuple_lit(e, ctx, want, consume)
        if isinstance(e, A.NoneLit):
            if want is not None and want.kind == "optional":
                return "None", want
            if want == UNIT and not ctx.in_spec:
                return "()", UNIT  # `var x: NoneType = None`
            raise err(sp, "`None` needs an Optional context")
        if isinstance(e, A.Lambda):
            raise err(sp, "lambda outside forall()/exists()")
        raise err(sp, f"unsupported expression {type(e).__name__}")

    def int_lit(self, v: int, want: Optional[RType], ctx: Ctx, sp: Span) -> tuple[str, RType]:
        if ctx.in_spec and ctx.bv and want is not None and want.is_int and want.int_info.min <= v <= want.int_info.max:
            info = want.int_info
            return (f"{v}{info.rust}" if v >= 0 else f"({v}{info.rust})"), want
        if ctx.in_spec:
            # Spec arithmetic is mathematical; literals are `int` (suffixed so Verus never has to guess).
            return (f"{v}int" if v >= 0 else f"(-{-v}int)"), SPECINT
        t = want if want is not None and want.is_int else INT
        info = t.int_info
        if not info.min <= v <= info.max:
            if not ctx.wrapping:
                raise err(sp, f"literal {v} does not fit in {t} (Mojo would wrap it silently)")
            # under @wrapping / --wrapping: Mojo's truncation to the width (observed: `var a: Int8 = 300` is 44)
            m = 1 << info.bits
            v = v % m
            if info.signed and v > info.max:
                v -= m
        if v < 0:
            return f"({v}{info.rust})", t
        return f"{v}{info.rust}", t

    def name(self, e: A.Name, ctx: Ctx, consume: bool, want: Optional[RType] = None) -> tuple[str, RType]:
        if e.id in self.math_consts and ctx.lookup(e.id) is None and not ctx.in_spec:
            ft = want if want is not None and want.kind == "float" else RType("float", "Float64")
            return self.float_lit(A.FloatLit(e.span, self.math_consts[e.id]), ft, ctx)  # `pi`: a FloatLiteral
        if e.id == "self" and ctx.init is not None and not ctx.init.built and not ctx.in_spec:
            raise err(e.span, "using `self` before every field is initialized (P26)")
        v = ctx.lookup(e.id)
        if v is not None and v.conv == "placeref":
            return self.expr(getattr(v, "place"), ctx, want, consume=consume)  # a `ref` alias reads its place
        if v is not None and v.conv == "ptralias":
            raise err(e.span, f"the pointer `{e.id}` used as a value (dereference it with `{e.id}[]`)")
        if v is None:
            cv = ctx.cval(e.id)
            if cv is None:
                b = self.tenv.get(e.id)
                if isinstance(b, (int, bool)) and not isinstance(b, RType):
                    cv = b
                elif isinstance(b, FnRef):
                    raise err(e.span, f"`{e.id}` is a function; call it")
                elif isinstance(b, StrConst):
                    return self.str_lit(b.value, ctx)
                elif isinstance(b, FloatConst):
                    return self.float_lit(A.FloatLit(e.span, b.text), b.type, ctx)
                elif isinstance(b, SimdConst):
                    if ctx.in_spec:
                        raise err(e.span, f"the vector parameter `{e.id}` in a specification")
                    return b.code, b.type
            if isinstance(cv, LocalExprConst):
                return self.expr_const(cv.key, ctx, want, e.span)
            if isinstance(cv, TypedInt):
                return self.int_lit(int(cv), cv.type, ctx, e.span)  # keeps its type (`Int32(7)`)
            if cv is not None:
                if isinstance(cv, bool):
                    return ("true" if cv else "false"), BOOL
                # an untyped comptime integer takes the type its context expects, like a literal
                return self.int_lit(cv, want if want is not None and want.is_int else None, ctx, e.span)
            if e.id in self.str_consts:
                return self.str_lit(self.str_consts[e.id], ctx)
            if e.id in self.array_consts:
                t = self.array_consts[e.id][0]
                return (f"{const_rs(e.id)}@", seq_of(t.args[0])) if ctx.in_spec else (const_rs(e.id), t)
            if e.id in self.consts:
                t, val = self.consts[e.id]
                if not t.int_info.min <= val <= t.int_info.max:
                    if ctx.in_spec:
                        return f"{val}int", SPECINT  # (a mathematical integer in a specification)
                    raise err(e.span, f"`{e.id}` ({val}) does not fit in {t}: materializing it at run time "
                                      "(Mojo wraps it) is not modeled")
                return (f"({const_rs(e.id)} as int)" if ctx.in_spec else const_rs(e.id)), (SPECINT if ctx.in_spec else t)
            if e.id in self.expr_consts:
                return self.expr_const(e.id, ctx, want, e.span)
            if e.id == "result":
                raise err(e.span, "`result` is only available in @ensures")
            if e.id == "error":
                raise err(e.span, "`error` is only available in @ensures_err")
            raise self.unknown_name(e.span, "name", e.id)
        if e.id == "self" and ctx.init is not None and not ctx.init.built and not ctx.in_spec:
            raise err(e.span, "using `self` before every field is initialized (P26)")
        if v.conv == "ghost" and not ctx.in_spec:
            raise err(e.span, f"ghost variable `{e.id}` used in executable code")
        if v.conv == "fnref":
            raise err(e.span, f"`{e.id}` is a function; call it")
        if v.conv == "moved":
            raise err(e.span, f"`{e.id}` was moved into a task")
        if v.conv in ("coro", "task", "taskgroup"):
            if not ctx.allow_coro:
                raise err(e.span, f"`{e.id}` is a pending {'coroutine' if v.conv == 'coro' else 'task'}: it can only be "
                                  "awaited/joined")
            return v.rust, v.type
        if ctx.pending:
            self.pending_use(e.id, False, ctx, e.span)
        if v.type.kind == "token" and not ctx.in_spec:
            raise err(e.span, f"`{e.id}` is a ghost token: it can only be passed, moved (`^`) or used in specs")
        if v.conv == "spanref":
            r, iv = getattr(v, "elem")
            if ctx.in_spec:
                code = f"{self.span_view(r, ctx, e.span)}[{iv} as int]"
                return (f"({code} as int)", SPECINT) if r.et.is_int else (code, r.et)
            return f"{self.span_getter(r)}({self.span_base_exec(r, ctx, False, e.span)}, {r.off}, {r.len}, {iv})", r.et
        if v.span is not None:
            if ctx.in_spec:
                return self.span_view(v.span, ctx, e.span), seq_of(v.span.et)
            raise err(e.span, f"`{e.id}` is a Span: index it, take len(), iterate, compare it or pass it to a Span argument")
        if ctx.in_spec and v.type.kind == "float":
            raise err(e.span, f"`{e.id}` is a float: floats have no specification (their values are opaque)")
        if ctx.in_spec and v.type.kind == "ptr":
            return f"({v.rust} as int)", v.type
        if ctx.in_spec and v.type.kind == "simd":
            code = v.rust
            if v.conv == "mut":
                code = f"*final({v.rust})" if ctx.spec_clause == "ensures" else (
                    f"*old({v.rust})" if ctx.spec_clause == "ensures_old" else f"*{v.rust}")
            return f"{code}@", v.type  # lanes as a Seq; the width stays in the type
        if ctx.in_spec:
            code = v.rust
            if v.conv == "mut":
                # Verus new-mut-ref style: requires sees entry values, ensures must say old()/final().
                if ctx.spec_clause == "ensures":
                    inner = f"final({v.rust})"
                elif ctx.spec_clause == "ensures_old":
                    inner = f"old({v.rust})"
                else:
                    inner = v.rust
                if v.type.trivial or ctx.spec_clause in ("ensures", "ensures_old"):
                    # whole values are the referent (`*final(t) == T {...}`); collections keep their view
                    deref = v.type.trivial or v.type.kind in ("struct", "variant", "tuple", "optional")
                    code = f"(*{inner})" if deref and not v.type.trivial else (f"*{inner}" if deref else inner)
            if v.type.is_int or v.type == SPECNAT or v.type.kind == "codepoint":
                return f"({code} as int)", SPECINT  # nat values join int arithmetic (cast back where nat is needed)
            if v.type.kind in ("list", "array", "simd"):
                return f"{code}@", seq_of(v.type.args[0])
            if v.type.kind == "dict":
                return f"{code}@", RType("map", "", v.type.args)
            if v.type.kind == "set":
                return f"{code}@", RType("sset", "", v.type.args)
            if v.type.kind == "string":
                return f"{code}@", SSTR
            return code, v.type
        if v.conv == "mut" and v.type.trivial:
            return f"*{v.rust}", v.type
        if consume is True and v.type.kind in ("string", "arc"):
            return f"{v.rust}.m2v_copy()", v.type  # String and ArcPointer are ImplicitlyCopyable (P8)
        if consume is True and v.type.kind == "optional" and v.type.args[0].kind in ("string", "arc"):
            return self.copy_expr(v.type, v.rust), v.type  # an Optional of an ImplicitlyCopyable value
        if consume is True and v.type.kind == "struct":
            info = self.structs[v.type.name]
            if info.implicitly_copyable and not info.is_copy:
                # Mojo copies ImplicitlyCopyable values on use; Rust would move them (P8).
                if not info.copy_ok:
                    raise err(e.span, f"implicit copy of `{info.name}` (fields cannot be copied yet)")
                return f"{v.rust}.m2v_copy()", v.type
        return v.rust, v.type

    def unary(self, e: A.UnaryOp, ctx: Ctx, want: Optional[RType]) -> tuple[str, RType]:
        if e.op == "not":
            return f"!{self.cond(e.operand, ctx)}", BOOL
        if e.op == "-" and isinstance(e.operand, A.IntLit):
            return self.int_lit(-e.operand.value, want, ctx, e.span)
        st_ = self.peek_type(e.operand, ctx)
        dunder = {"-": "__neg__", "+": "__pos__", "~": "__invert__"}.get(e.op)
        if dunder and st_ is not None and st_.kind == "struct" and st_.name in self.structs \
                and dunder in self.structs[st_.name].methods:
            return self.expr(A.Call(e.span, A.Attribute(e.span, e.operand, dunder), []), ctx)  # `-c`: `c.__neg__()`
        code, t = self.expr(e.operand, ctx, want)
        if t.kind == "float" and e.op == "-" and not ctx.in_spec:
            return f"mojo_neg_{t.rust()}({code})", t
        if t.kind == "simd" and e.op == "-" and not ctx.in_spec and t.args[0].kind == "float":
            return f"{self.simd_helper(simd_rs.fneg(t.args[0].rust(), int(t.name)))}({code})", t
        if t.kind == "simd" and e.op == "~" and not ctx.in_spec and (t.args[0].is_int or t.args[0] == BOOL):
            return f"{self.simd_helper(simd_rs.invert(t.args[0].rust(), int(t.name)))}({code})", t
        if t.kind == "simd" and e.op == "-" and not ctx.in_spec:
            et = t.args[0]
            if not et.is_int or not et.int_info.signed:
                raise err(e.span, f"negating {t}")
            return f"{self.simd_helper(simd_rs.neg(et.rust(), et.int_info, int(t.name), ctx.wrapping))}({code})", t
        if t == BOOL and e.op == "~":
            return f"!({code})", BOOL  # `~b` on a Bool is `not b` (observed)
        if not t.is_integral:
            raise err(e.span, f"unary `{e.op}` on {t}")
        if e.op == "-":
            if t.is_int and not t.int_info.signed:
                raise err(e.span, "negating an unsigned integer")
            if ctx.wrapping and t.is_int and not ctx.in_spec:
                return f"mojo_wrapping_neg_{t.int_info.rust}({code})", t
            if ctx.in_spec and t.is_int:
                return f"(-({code} as int))", SPECINT  # Verus: negation of a fixed-width spec value is an int
            return f"(-{code})", t
        if e.op == "+":
            return code, t
        if e.op == "~":
            if ctx.in_spec and not ctx.bv:
                ctx.bv += 1
                try:
                    code, t = self.expr(e.operand, ctx)
                finally:
                    ctx.bv -= 1
                if not t.is_int:
                    raise err(e.span, f"`~` on {t} in a spec (the operand needs a fixed width)")
                return f"((!{code}) as int)", SPECINT
            if t.is_spec_int:
                raise err(e.span, "`~` in a spec (the operand needs a fixed width)")
            return f"(!{code})", t
        raise err(e.span, f"unary `{e.op}`")

    @staticmethod
    def has_true_div(e: A.Expr) -> bool:
        """A literal expression with a `/` in it (the IntLiteral operands of `/` make a FloatLiteral)."""
        if isinstance(e, A.BinOp):
            return e.op == "/" or ExpressionsMixin.has_true_div(e.left) or ExpressionsMixin.has_true_div(e.right)
        if isinstance(e, A.UnaryOp):
            return ExpressionsMixin.has_true_div(e.operand)
        return False

    @staticmethod
    def literal_value(e: A.Expr) -> Optional[int]:
        """The exact value of an expression made only of integer literals: Mojo evaluates it at compile time as an
        arbitrary-precision IntLiteral (observed: `9223372036854775807 * (-5) % m` does not wrap), so it is folded
        rather than computed in Int (found by tests/qa/fuzz.py)."""
        if isinstance(e, A.IntLit):
            return e.value
        if isinstance(e, A.UnaryOp) and e.op in ("-", "+", "~"):
            v = ExpressionsMixin.literal_value(e.operand)
            if v is None:
                return None
            return -v if e.op == "-" else (v if e.op == "+" else ~v)
        if isinstance(e, A.BinOp) and e.op in ("+", "-", "*", "//", "%", "&", "|", "^", "<<", ">>"):
            a, b = ExpressionsMixin.literal_value(e.left), ExpressionsMixin.literal_value(e.right)
            if a is None or b is None:
                return None
            if e.op in ("//", "%") and b == 0:
                return None
            if e.op in ("<<", ">>") and not 0 <= b <= 4096:
                return None
            ops = {"+": lambda: a + b, "-": lambda: a - b, "*": lambda: a * b, "//": lambda: a // b,
                   "%": lambda: a % b, "&": lambda: a & b, "|": lambda: a | b, "^": lambda: a ^ b,
                   "<<": lambda: a << b, ">>": lambda: a >> b}
            v = ops[e.op]()  # Python's // and % are floor operations, like Mojo's
            return v if abs(v) < (1 << 4096) else None
        return None

    BIN_DUNDERS = {"+": "__add__", "-": "__sub__", "*": "__mul__", "/": "__truediv__", "//": "__floordiv__",
                   "%": "__mod__", "**": "__pow__", "<<": "__lshift__", ">>": "__rshift__", "&": "__and__",
                   "|": "__or__", "^": "__xor__", "@": "__matmul__"}

    def binop(self, e: A.BinOp, ctx: Ctx, want: Optional[RType]) -> tuple[str, RType]:
        if self.math_consts and not ctx.in_spec:
            def lit(x: A.Expr) -> A.Expr:  # `pi / 2.0` folds exactly, like any FloatLiteral expression
                if isinstance(x, A.Name) and x.id in self.math_consts and ctx.lookup(x.id) is None:
                    return A.FloatLit(x.span, self.math_consts[x.id])
                if isinstance(x, A.BinOp):
                    return replace(x, left=lit(x.left), right=lit(x.right))
                if isinstance(x, A.UnaryOp):
                    return replace(x, operand=lit(x.operand))
                return x
            e = lit(e)  # type: ignore[assignment]
        lv = self.literal_value(e)
        if lv is not None and not ctx.bv:
            return self.int_lit(lv, want, ctx, e.span)  # a compile-time IntLiteral expression (exact)
        if self.has_true_div(e) and self.literal_fraction(e) is not None:
            # `/` on IntLiterals is a FloatLiteral (`7 / 2` is 3.5, `8 / 2` is 4.0; observed)
            if ctx.in_spec:
                raise err(e.span, "`/` on integer literals is a float literal (not supported in specifications)")
            ft = want if want is not None and want.kind == "float" else RType("float", "Float64")
            return self.float_binop(e, ft, ft, ctx)
        if ctx.in_spec and (ctx.bv or e.op in BIN_BITS or e.op in ("<<", ">>")):
            return self.bv_binop(e, ctx, want)
        if not ctx.in_spec:
            lt0, rt0 = self.peek_type(e.left, ctx), self.peek_type(e.right, ctx)
            dn = self.BIN_DUNDERS.get(e.op)
            if dn is not None and lt0 is not None and lt0.kind == "struct" and lt0.name in self.structs \
                    and dn in self.structs[lt0.name].methods:
                return self.expr(A.Call(e.span, A.Attribute(e.span, e.left, dn), [e.right]), ctx)  # `a.__add__(b)`
            rdn = "__r" + dn[2:] if dn is not None else None
            if rdn is not None and rt0 is not None and rt0.kind == "struct" and rt0.name in self.structs \
                    and rdn in self.structs[rt0.name].methods:
                # `b.__radd__(a)`: Mojo evaluates a, then b, then calls the method
                a, b = self.hoist_operands([e.left, e.right], ctx, e.span)
                return self.expr(A.Call(e.span, A.Attribute(e.span, b, rdn), [a]), ctx)
            if (lt0 is not None and lt0.kind == "simd") or (rt0 is not None and rt0.kind == "simd"):
                return self.simd_binop(e, lt0, rt0, ctx)
            if (lt0 is not None and lt0.kind == "float") or (rt0 is not None and rt0.kind == "float") \
                    or isinstance(e.left, A.FloatLit) or isinstance(e.right, A.FloatLit):
                if lt0 is None and isinstance(e.left, A.FloatLit):
                    lt0 = rt0 if rt0 is not None and rt0.kind == "float" else \
                        want if want is not None and want.kind == "float" else RType("float", "Float64")
                if self.literal_fraction(e) is not None and want is not None and want.kind == "float":
                    lt0 = rt0 = want  # a literal expression takes the float type its context expects
                return self.float_binop(e, lt0, rt0, ctx)
            if (lt0 is not None and lt0.kind == "simd") or (rt0 is not None and rt0.kind == "simd"):
                return self.simd_binop(e, lt0, rt0, ctx)
        if e.op == "+" and (self.is_str_expr(e.left, ctx) or self.is_str_expr(e.right, ctx)):
            l, lt = self.expr(e.left, ctx)
            r, rt = self.expr(e.right, ctx)
            if lt.kind not in ("string", "sstr") or rt.kind not in ("string", "sstr"):
                raise err(e.span, f"`+` on {lt} and {rt}")
            if ctx.in_spec:
                return f"({l} + {r})", SSTR
            return f"mstr_concat(&{l}, &{r})", STRING
        if e.op == "*" and self.is_str_expr(e.left, ctx):
            l, lt = self.expr(e.left, ctx)
            r, rt = self.expr(e.right, ctx, want=INT)
            if rt not in (INT, SPECINT):
                raise err(e.span, f"`*` on {lt} and {rt}")
            if ctx.in_spec:
                return f"repeat_seq({l}, {r})", SSTR
            return f"mstr_repeat(&{l}, {r})", STRING
        if e.op in self.SET_BINOPS and not ctx.in_spec:
            st0 = self.peek_type(e.left, ctx)
            if st0 is not None and st0.kind == "set":
                # `a | b` and the others: Set's methods (`__or__` is `union`, ...)
                return self.expr(A.Call(e.span, A.Attribute(e.span, e.left, self.SET_BINOPS[e.op]), [e.right]), ctx, want)
        if e.op in BIN_BITS and not ctx.in_spec:
            lt0 = self.peek_type(e.left, ctx)
            if lt0 == BOOL:
                l, lt = self.expr(e.left, ctx)
                r, rt = self.expr(e.right, ctx)
                if rt != BOOL:
                    raise err(e.span, f"`{e.op}` on {lt} and {rt}")
                return f"({l} {e.op} {r})", BOOL  # both operands evaluated (no short circuit), as in Mojo
        # literal on one side takes the other side's type
        if isinstance(e.left, A.IntLit) and not isinstance(e.right, A.IntLit):
            r, rt = self.expr(e.right, ctx, want)
            l, lt = self.expr(e.left, ctx, rt)
        else:
            l, lt = self.expr(e.left, ctx, want)
            r, rt = self.expr(e.right, ctx, lt)
        if ctx.in_spec and e.op == "+" and lt.kind == rt.kind == "seq" and lt == rt:
            return f"{l}.add({r})", lt  # spec concatenation of two Lists/Spans (vstd `Seq::add`)
        if not (lt.is_integral and rt.is_integral):
            raise err(e.span, f"`{e.op}` on {lt} and {rt}")
        if ctx.in_spec:
            if e.op in BIN_ARITH:
                return f"({l} {e.op} {r})", SPECINT
            if e.op in PRELUDE_DIV:
                return f"{PRELUDE_DIV[e.op]}({l}, {r})", SPECINT
            if e.op == "**":
                return f"pow({l}, ({r}) as nat)", SPECINT
            raise err(e.span, f"`{e.op}` in a spec (use prove(..., by=bit_vector) on exec values)")
        if lt != rt:
            raise err(e.span, f"`{e.op}` on different integer types {lt} and {rt} (Mojo has no implicit conversion)")
        t = lt
        rust = t.int_info.rust
        if ctx.wrapping and (e.op in BIN_ARITH or e.op in ("//", "%")):
            # @wrapping: Mojo's semantics exactly (wrap modulo 2^bits; `//`/`%` by zero give 0)
            name = {"+": "add", "-": "sub", "*": "mul", "//": "floordiv", "%": "floormod"}[e.op]
            return f"mojo_wrapping_{name}_{rust}({l}, {r})", t
        if e.op in BIN_ARITH:
            # Strict mode: Verus proves the absence of overflow (P1).
            return f"({l} {e.op} {r})", t
        if e.op in PRELUDE_DIV:
            return f"mojo_{PRELUDE_DIV[e.op]}_{rust}({l}, {r})", t
        if e.op in BIN_BITS:
            return f"({l} {e.op} {r})", t
        if e.op == "<<":
            return f"mojo_shl_{rust}({l}, {r})", t
        if e.op == ">>":
            return f"mojo_shr_{rust}({l}, {r})", t
        if e.op == "**":
            if t.int_info.bits > 64:
                raise err(e.span, f"`**` on {t}")
            # Mojo's `_powi` (std simd.mojo): wrapping square-and-multiply; strict mode proves the exact power fits
            return (f"mojo_wpow_{rust}({l}, {r})" if ctx.wrapping else f"mojo_pow_{rust}({l}, {r})"), t
        raise err(e.span, f"operator `{e.op}`")

    # ---------------------------------------------------------------- fixed-width spec values (bit vectors)

    def reveal_code(self, kind: str, args: list[A.Expr], sp: Span) -> str:
        if kind == "reveal" and len(args) == 1 and isinstance(args[0], A.Attribute) \
                and isinstance(args[0].value, A.Name):
            # `reveal(S.method)`: the method of S (of every instance of a generic S)
            sname, m = args[0].value.id, args[0].attr
            infos = [i for i in self.structs.values() if i.decl.name == sname and m in i.methods]
            if not infos:
                raise err(sp, f"reveal({sname}.{m}): no such (instantiated) method")
            return "; ".join(f"reveal({i.name}::{g.rust})" for i in infos for g in i.methods[m])
        if kind == "reveal":
            if len(args) != 1 or not isinstance(args[0], A.Name):
                raise err(sp, "reveal() takes a function name or `Struct.method`")
            return f"reveal({rname(args[0].id)})"
        if len(args) != 2 or not isinstance(args[0], A.Name) or not isinstance(args[1], A.IntLit):
            raise err(sp, "reveal_with_fuel(f, n) takes a function name and an integer literal")
        return f"reveal_with_fuel({rname(args[0].id)}, {args[1].value})"

    def spec_coerce(self, e: A.Expr, ctx: Ctx, target: RType) -> str:
        """A spec value of an integer type `target` (a spec function's result or parameter): `int`, `nat`
        (Verus coerces only explicitly), or a fixed width (kept exactly in bv mode; other values are cast,
        which Verus specifies only within the type's range)."""
        if target.kind == "tuple" and isinstance(e, A.TupleLit) and len(e.elts) == len(target.args):
            parts = [self.spec_coerce(x, ctx, t) if t.is_integral else self.expr(x, ctx)[0]
                     for x, t in zip(e.elts, target.args)]
            return f"({', '.join(parts)},)" if len(parts) == 1 else f"({', '.join(parts)})"
        if target.is_int:
            ctx.bv += 1
            try:
                code, t = self.expr(e, ctx, want=target)
            finally:
                ctx.bv -= 1
            return code if t == target else f"(({code}) as {target.rust()})"
        code, t = self.expr(e, ctx, want=target if target.is_integral else None)
        if target == SPECNAT:
            return code if t == SPECNAT else f"(({code}) as nat)"
        if target == SPECINT and (t.is_int or t == SPECNAT):
            return f"(({code}) as int)"
        return code

    def _bv_form(self, e: A.Expr) -> bool:
        """Expressions whose fixed-width typing is kept in bv mode (everything else is evaluated as usual)."""
        if isinstance(e, (A.Name, A.IntLit, A.BoolLit, A.BinOp, A.UnaryOp, A.Compare, A.BoolOp, A.Attribute,
                          A.IfExp)):
            return True
        return isinstance(e, A.Call) and isinstance(e.func, A.Name) and (e.func.id in INT_TYPES
                                                                          or e.func.id in ("implies", "iff"))

    def _fixed_init(self, e: A.Expr, ctx: Ctx) -> bool:
        if isinstance(e, A.Call) and isinstance(e.func, A.Name) and e.func.id in INT_TYPES:
            return True
        return self._has_bits(e) and not isinstance(e, (A.Compare, A.BoolOp))

    def static_type(self, e: A.Expr, ctx: Ctx) -> Optional[RType]:
        """The declared Mojo type of a variable, field or element (without translating anything)."""
        if isinstance(e, A.Name):
            v = ctx.lookup(e.id)
            if v is not None:
                return v.type
            if e.id in self.consts:
                return self.consts[e.id][0]
            return None
        if isinstance(e, A.Attribute):
            bt = self.static_type(e.value, ctx)
            if bt is not None and bt.kind == "struct" and bt.name in self.structs:
                return dict(self.structs[bt.name].fields).get(e.attr)
            return None
        if isinstance(e, A.Subscript) and len(e.index) == 1 and not e.kw:
            bt = self.static_type(e.value, ctx)
            if bt is not None and bt.kind in ("list", "array"):
                return bt.args[0]
        return None

    def fixed_type(self, e: A.Expr, ctx: Ctx) -> Optional[RType]:
        t = self.static_type(e, ctx)
        return t if t is not None and t.is_int else None

    @staticmethod
    def _has_bits(e: object) -> bool:
        if isinstance(e, A.BinOp) and (e.op in BIN_BITS or e.op in ("<<", ">>")):
            return True
        if isinstance(e, A.UnaryOp) and e.op == "~":
            return True
        if isinstance(e, A.Lambda):
            return False
        if isinstance(e, A.Expr):
            for val in vars(e).values():
                for y in (val if isinstance(val, (list, tuple)) else [val]):
                    if ExpressionsMixin._has_bits(y):
                        return True
        return False

    def bv_operands(self, e: A.BinOp, ctx: Ctx, want: Optional[RType]) -> tuple[str, RType, str, RType]:
        ctx.bv += 1
        try:
            if isinstance(e.left, A.IntLit) and not isinstance(e.right, A.IntLit):
                r, rt = self.expr(e.right, ctx, want)
                l, lt = self.expr(e.left, ctx, rt)
            else:
                l, lt = self.expr(e.left, ctx, want)
                r, rt = self.expr(e.right, ctx, lt)
        finally:
            ctx.bv -= 1
        return l, lt, r, rt

    def _seq_elem_type(self, e: A.Expr, ctx: Ctx) -> Optional[RType]:
        """The fixed-width element type of `xs[i]` when xs is a spec function's List argument (a Seq)."""
        if isinstance(e, A.Subscript) and len(e.index) == 1 and not e.kw and not isinstance(e.index[0], A.Slice):
            bt = self.static_type(e.value, ctx)
            if bt is not None and bt.kind == "seq" and bt.args and bt.args[0].is_int:
                return bt.args[0]
        return None

    @staticmethod
    def _arith_operand(e: A.Expr) -> bool:
        """`q - 1`, `p + 1`, `(a + b) * c`: arithmetic over the operands (Verus gives it the type `int`)."""
        return isinstance(e, A.BinOp) and e.op in BIN_ARITH

    def bv_binop(self, e: A.BinOp, ctx: Ctx, want: Optional[RType]) -> tuple[str, RType]:
        """Spec operators on fixed-width values (Verus's typing: bitwise operators, unsigned `/` and `%` keep
        the width; `+ - *` give `int`). Outside bv mode the result joins mathematical arithmetic as `int`."""
        outer = ctx.bv == 0
        l, lt, r, rt = self.bv_operands(e, ctx, want)
        op = e.op

        def as_int(c: str, t: RType) -> str:
            return f"({c} as int)" if t.is_int else c
        if op in BIN_BITS or op in ("<<", ">>"):
            if lt == BOOL and rt == BOOL and op in BIN_BITS:
                return {"&": f"({l} && {r})", "|": f"({l} || {r})", "^": f"({l} != {r})"}[op], BOOL
            if op in ("<<", ">>") and lt.is_int and rt.is_spec_int:
                return (f"(({l} {op} {r}) as int)", SPECINT) if outer else (f"({l} {op} {r})", lt)
            # a spec function's List[IntN] argument is a Seq: an element read directly as a bitwise operand keeps
            # its width (`ws[w] & m`). (Only here: elsewhere a cast `Int64(ws[w])` keeps its
            # established form, which existing proofs' triggers match.)
            if op in BIN_BITS or op in ("<<", ">>"):
                if lt.is_spec_int and self._seq_elem_type(e.left, ctx) is not None and _strip_as_int(l) is not None:
                    l, lt = _strip_as_int(l), self._seq_elem_type(e.left, ctx)
                if rt.is_spec_int and self._seq_elem_type(e.right, ctx) is not None and _strip_as_int(r) is not None:
                    r, rt = _strip_as_int(r), self._seq_elem_type(e.right, ctx)
            if op in BIN_BITS and (lt.is_int and rt.is_spec_int and self._arith_operand(e.right)
                                   or rt.is_int and lt.is_spec_int and self._arith_operand(e.left)):
                # `x & (q - 1)`: Verus types `q - 1` as `int`; Mojo computes it in the operands' width (exactly,
                # under strict checks; wrapping with --wrapping), which the cast states
                if rt.is_spec_int:
                    r, rt = f"(({r}) as {lt.rust()})", lt
                else:
                    l, lt = f"(({l}) as {rt.rust()})", rt
            if not (lt.is_int and rt.is_int):
                raise err(e.span, f"`{op}` on {lt} and {rt} in a spec (bitwise operators need fixed-width integers; "
                                  "cast with UInt32(...) etc.)")
            if lt != rt and op in BIN_BITS:
                raise err(e.span, f"`{op}` on different integer types {lt} and {rt}")
            if op in ("<<", ">>") and rt.int_info.signed:
                r = f"({r} as u32)"  # Verus shifts by unsigned amounts (as the exec shifts do)
            code, t = f"({l} {op} {r})", lt
        elif op in ("//", "%", "/") and lt.is_int and lt == rt and not lt.int_info.signed:
            code, t = f"({l} {'%' if op == '%' else '/'} {r})", lt  # unsigned: floor = truncation
        elif not (lt.is_integral and rt.is_integral):
            raise err(e.span, f"`{op}` on {lt} and {rt}")
        elif op in BIN_ARITH:
            return f"({as_int(l, lt)} {op} {as_int(r, rt)})", SPECINT
        elif op in PRELUDE_DIV:
            return f"{PRELUDE_DIV[op]}({as_int(l, lt)}, {as_int(r, rt)})", SPECINT
        elif op == "**":
            return f"pow({as_int(l, lt)}, ({as_int(r, rt)}) as nat)", SPECINT
        else:
            raise err(e.span, f"operator `{op}`")
        if outer:
            return f"({code} as int)", SPECINT
        return code, t

    def bv_unify(self, lcode: str, lt: RType, rcode: str, rt: RType) -> tuple[str, RType, str, RType]:
        """Comparison operands in bv mode: same fixed width, else both as `int`."""
        if lt == rt or not (lt.is_integral and rt.is_integral):
            return lcode, lt, rcode, rt
        return (f"({lcode} as int)" if lt.is_int else lcode), SPECINT, \
            (f"({rcode} as int)" if rt.is_int else rcode), SPECINT

    def lit_value(self, x: A.Expr, ctx: Ctx):
        """The exact value of a FloatLiteral expression, also through a local `comptime c = 0.1 + 0.2`."""
        if isinstance(x, A.Name) and ctx.lookup(x.id) is None and isinstance(ctx.cval(x.id), LocalExprConst):
            x = self.expr_consts[ctx.cval(x.id).key][1]  # type: ignore[union-attr]
        if not self.has_float_lit(x):
            return None
        return self.literal_fraction(x)

    @staticmethod
    def has_float_lit(x: A.Expr) -> bool:
        found: list[bool] = []
        A.transform(x, lambda y: found.append(True) if isinstance(y, A.FloatLit) else None)
        return bool(found)

    def compare(self, e: A.Compare, ctx: Ctx) -> tuple[str, RType]:
        operands = [e.left] + list(e.comparators)
        if all(op in ("==", "!=") for op in e.ops) and all(
                self._is_type_expr(x) or (isinstance(x, A.Name) and x.id in ("Float32", "Float64", "Scalar", "SIMD"))
                for x in operands) and not any(isinstance(x, A.Name) and ctx.lookup(x.id) is not None for x in operands):
            # `Float32 == Scalar[DType.float32]`: a comparison of types, decided at compile time
            ts = [self.resolve_type(self.type_from_expr(x)) for x in operands]
            ok = all((a == b) == (op == "==") for a, b, op in zip(ts, ts[1:], e.ops))
            return ("true" if ok else "false"), BOOL
        vals = [self.lit_value(x, ctx) for x in [e.left] + list(e.comparators)]
        if all(v is not None for v in vals) and all(op in ("==", "!=", "<", "<=", ">", ">=") for op in e.ops):
            # FloatLiteral expressions compare exactly at compile time (`0.1 + 0.2 == 0.3` is True; in Float64 it
            # would be False)
            import operator
            fn = {"==": operator.eq, "!=": operator.ne, "<": operator.lt, "<=": operator.le, ">": operator.gt,
                  ">=": operator.ge}
            ok = all(fn[op](vals[i], vals[i + 1]) for i, op in enumerate(e.ops))
            return ("true" if ok else "false"), BOOL
        if ctx.in_spec and not ctx.bv and self._has_bits(e):
            ctx.bv += 1
            try:
                return self.compare(e, ctx)
            finally:
                ctx.bv -= 1
        if len(e.ops) == 1 and e.ops[0] in ("is", "is not"):
            if not isinstance(e.comparators[0], A.NoneLit):
                raise err(e.span, "`is` is only supported as `x is None` / `x is not None`")
            code, t = self.expr(e.left, ctx)
            if t.kind != "optional":
                raise err(e.span, f"`is None` on {t}")
            neg = e.ops[0] == "is not"
            if ctx.in_spec:
                return (f"!({code} is None)" if neg else f"({code} is None)"), BOOL
            return (f"{code}.is_some()" if neg else f"{code}.is_none()"), BOOL
        if not ctx.in_spec and len(e.ops) == 1 and e.ops[0] in ("==", "!=") \
                and (self.is_span_expr(e.left, ctx) or self.is_span_expr(e.comparators[0], ctx)):
            return self.span_compare(e, ctx)
        if not ctx.in_spec:
            ops = [e.left] + list(e.comparators)
            lit = lambda x: isinstance(x, A.IntLit) or (isinstance(x, A.UnaryOp) and x.op == "-"  # noqa: E731
                                                       and isinstance(x.operand, A.IntLit))
            if any(lit(x) for x in ops) and any(not lit(x) and (self.peek_type(x, ctx) or UNIT).kind == "float"
                                               for x in ops):
                # an integer literal compared with a float becomes a float literal (Mojo's IntLiteral conversion)
                conv = [A.FloatLit(x.span, str(x.value if isinstance(x, A.IntLit) else -x.operand.value))
                        if lit(x) else x for x in ops]
                e = replace(e, left=conv[0], comparators=conv[1:])
        if len(e.ops) > 1 and not ctx.in_spec and not ctx.no_hoist:
            # a complex middle operand is evaluated once, into a temporary (in order: the operands before it have
            # no effects)
            comps = list(e.comparators)
            for k in range(len(comps) - 1):
                c = comps[k]
                if isinstance(c, (A.Name, A.IntLit)):
                    continue
                if not all(self._effect_free(x) for x in [e.left] + comps[:k]):
                    break
                code, t = self.expr(c, ctx)
                tmp = ctx.fresh("cm")
                ctx.pre.append((f"let {tmp}: {t.rust()} = {code};", e.span))
                ctx.declare(tmp, Var(tmp, t, "local", mutable=False))
                comps[k] = A.Name(c.span, tmp)
            e = replace(e, comparators=comps)
        parts: list[str] = []
        left_e = e.left
        lcode, lt = None, None
        if len(e.ops) == 1 and e.ops[0] in ("in", "not in") and self.keyed_types and ctx.in_spec:
            ct_ = self.peek_type(e.comparators[0], ctx)
            if ct_ is not None and ct_.kind in ("kdict", "kset") and self.keyed_verified(ct_):
                cc_, _ = self.expr(e.comparators[0], ctx)
                kc_, kt_ = self.expr(e.left, ctx)
                if kt_ != ct_.args[0]:
                    raise err(e.span, f"a key {kt_} where {ct_.args[0]} is expected")
                return (f"{cc_}.has({kc_})" if e.ops[0] == "in" else f"!{cc_}.has({kc_})"), BOOL
        if len(e.ops) == 1 and e.ops[0] in ("in", "not in") and self.keyed_types and not ctx.in_spec:
            ct_ = self.peek_type(e.comparators[0], ctx)
            if ct_ is not None and ct_.kind in ("kdict", "kset"):
                cc_, _ = self.expr(e.comparators[0], ctx)
                code_ = f"{cc_}.contains({self.keyed_arg(e.left, ct_, ctx)})"
                return (code_ if e.ops[0] == "in" else f"!{code_}"), BOOL
        if len(e.ops) == 1 and e.ops[0] in ("in", "not in"):
            return self.membership(e, ctx)
        for op, right_e in zip(e.ops, e.comparators):
            if op in ("in", "not in", "is", "is not"):
                raise err(e.span, f"chained `{op}`")
            if lcode is None:
                if isinstance(left_e, (A.IntLit, A.NoneLit, A.ListLit)) and not isinstance(right_e, (A.IntLit, A.NoneLit, A.ListLit)):
                    rcode, rt = self.expr(right_e, ctx)
                    lcode, lt = self.expr(left_e, ctx, rt)
                else:
                    lcode, lt = self.expr(left_e, ctx)
                    rcode, rt = self.expr(right_e, ctx, lt)
            else:
                rcode, rt = self.expr(right_e, ctx, lt)
            assert lt is not None
            if ctx.in_spec and ctx.bv:
                if lt != rt and isinstance(left_e, A.IntLit) and rt.is_int:
                    lcode, lt = self.expr(left_e, ctx, rt)
                lcode, lt, rcode, rt = self.bv_unify(lcode, lt, rcode, rt)
            if not ctx.in_spec and lt != rt:
                raise err(e.span, f"comparing {lt} with {rt}")
            if ctx.in_spec and op in ("==", "!=") and lt != rt and lt.kind == rt.kind == "tuple" \
                    and len(lt.args) == len(rt.args) \
                    and all(a == b or (a.is_integral and b.is_integral) for a, b in zip(lt.args, rt.args)):
                # tuples of different integer types: element by element, as mathematical integers
                def el(c: str, t: RType, k: int) -> str:
                    return f"(({c}).{k} as int)" if t.is_int or t == SPECNAT else f"({c}).{k}"
                eqs = " && ".join(f"{el(lcode, a, k)} == {el(rcode, b, k)}"
                                  for k, (a, b) in enumerate(zip(lt.args, rt.args)))
                parts.append(f"({eqs})" if op == "==" else f"!({eqs})")
                left_e = right_e
                lcode, lt = rcode, rt
                continue
            if ctx.in_spec and lt != rt and not (lt.is_integral and rt.is_integral):
                raise err(e.span, f"comparing {lt} with {rt}")
            if ctx.in_spec and (lt.kind == "float" or rt.kind == "float"):
                raise err(e.span, "floats in specifications (float values are opaque to Verus)")
            if lt.kind == "float" and rt.kind == "float" and lt == rt and not ctx.in_spec:
                parts.append(f"{lcode} {op} {rcode}")  # IEEE comparison (Verus knows nothing about it)
                left_e = right_e
                lcode, lt = rcode, rt
                continue
            if (op in self.SET_CMP or op in ("==", "!=")) and lt.kind == "set" and lt == rt and not ctx.in_spec:
                # `a <= b` on Sets: issubset (and the others: Set.__le__ ...); `==`: same length, all contained
                code_, _ = self.expr(A.Call(e.span, A.Attribute(e.span, left_e, self.SET_CMP.get(op, "m2v_eq")),
                                            [right_e]), ctx)
                parts.append(f"!({code_})" if op == "!=" else code_)
                left_e = right_e
                lcode, lt = rcode, rt
                continue
            if op in ("<", "<=", ">", ">=") and lt.kind == "tuple" and lt == rt and all(
                    x.is_integral or x == BOOL or x.kind == "string" for x in lt.args):
                # Tuple ordering (std/builtin/tuple.mojo `_compare`): lexicographic over the elements
                a_, b_ = (left_e, right_e) if self._effect_free(left_e) and self._effect_free(right_e) \
                    else self.hoist_operands([left_e, right_e], ctx, e.span)
                x_, y_ = (a_, b_) if op in ("<", "<=") else (b_, a_)
                sp_ = e.span
                at = lambda z, k: A.Subscript(sp_, z, [A.IntLit(sp_, k)])  # noqa: E731
                acc: A.Expr = A.BoolLit(sp_, op in ("<=", ">="))
                for k in reversed(range(len(lt.args))):
                    acc = A.BoolOp(sp_, "or", [A.Compare(sp_, at(x_, k), ["<"], [at(y_, k)]),
                                               A.BoolOp(sp_, "and", [A.Compare(sp_, at(x_, k), ["=="], [at(y_, k)]), acc])])
                code_, _ = self.expr(acc, ctx)
                parts.append(f"({code_})")
                left_e = right_e
                lcode, lt = rcode, rt
                continue
            if op in ("<", "<=", ">", ">=") and lt.kind == "struct" and lt == rt and not ctx.in_spec:
                parts.append(self.struct_order(left_e, right_e, lt, op, ctx, e.span))
                left_e = right_e
                lcode, lt = rcode, rt
                continue
            if op not in ("==", "!=") and lt == BOOL and rt == BOOL:
                # Bools order as integers (False < True; observed)
                cast = (lambda c: f"(if {c} {{ 1int }} else {{ 0int }})") if ctx.in_spec else (lambda c: f"(({c}) as u8)")
                parts.append(f"({cast(lcode)} {op} {cast(rcode)})")
                left_e = right_e
                lcode, lt = rcode, rt
                continue
            if op not in ("==", "!=") and not (lt.is_integral and rt.is_integral) and lt.kind not in ("string", "sstr", "simd"):
                raise err(e.span, f"ordering comparison on {lt}")
            if lt.kind == "simd" or rt.kind == "simd":
                if lt != rt or op not in ("==", "!="):
                    raise err(e.span, f"`{op}` on {lt} and {rt} (use .eq/.lt/... for lane-wise masks)")
                if ctx.in_spec:
                    parts.append(f"{lcode} =~= {rcode}" if op == "==" else f"!({lcode} =~= {rcode})")
                else:
                    gen = simd_rs.fall_eq if lt.args[0].kind == "float" else simd_rs.all_eq
                    h = self.simd_helper(gen(lt.args[0].rust(), int(lt.name)))
                    parts.append(f"{h}({lcode}, {rcode})" if op == "==" else f"!{h}({lcode}, {rcode})")
            elif lt.kind in ("string", "sstr") or rt.kind in ("string", "sstr"):
                la_, ra_ = self._lit_str(left_e), self._lit_str(right_e)
                if ctx.in_spec and op in ("==", "!=") and la_ is not None and ra_ is not None and la_ != ra_:
                    # two different literals: a witness (length or a differing byte) lets Verus refute equality
                    sq = lambda bs: ("seq![" + ", ".join(f"{b}u8" for b in bs) + "]") if bs else "Seq::<u8>::empty()"
                    k = next((i for i in range(min(len(la_), len(ra_))) if la_[i] != ra_[i]), None)
                    w = f"{sq(la_)}.len() != {sq(ra_)}.len()" if k is None else f"{sq(la_)}[{k}] != {sq(ra_)}[{k}]"
                    ctx.pre.append((f"assert({w});" if ctx.mode == "proof" else f"proof {{ assert({w}); }}", e.span))
                parts.append(self.str_compare(lcode, rcode, lt, rt, op, ctx, e.span))
            elif not ctx.in_spec and op in ("==", "!=") and lt.kind == "struct":
                parts.append(self.struct_eq(left_e, right_e, lt, op, ctx, e.span))
            elif not ctx.in_spec and op in ("==", "!=") and lt.kind == "variant":
                if not self.variant_eq_ok(lt):
                    raise err(e.span, f"`{op}` on {lt} in executable code (members must be integers or Bool)")
                parts.append(f"{lcode} {op} {rcode}")
            elif not ctx.in_spec and op in ("==", "!=") and lt.kind in ("list", "array") and lt == rt \
                    and (lt.args[0].is_int or lt.args[0] == BOOL):
                # element-wise equality of integer/Bool lists (a generated, verified helper)
                et = lt.args[0].rust()
                name = f"m2v_seq_eq_{et}"
                self.simd_helper((name, f"""pub fn {name}(a: &[{et}], b: &[{et}]) -> (r: bool)
    ensures r == (a@ == b@),
{{
    if a.len() != b.len() {{
        return false;
    }}
    let mut i: usize = 0;
    while i < a.len()
        invariant i <= a@.len(), a@.len() == b@.len(), forall|j: int| 0 <= j < i ==> a@[j] == b@[j],
        decreases a.len() - i,
    {{
        if a[i] != b[i] {{
            return false;
        }}
        i = i + 1;
    }}
    proof {{ assert(a@ =~= b@); }}
    true
}}
"""))
                if lt.kind == "list":
                    la, ra = f"({lcode}).as_slice()", f"({rcode}).as_slice()"
                else:
                    la = lcode if lcode.startswith("&") else f"&{lcode}"
                    ra = rcode if rcode.startswith("&") else f"&{rcode}"
                parts.append(f"{name}({la}, {ra})" if op == "==" else f"!{name}({la}, {ra})")
            elif not ctx.in_spec and op in ("==", "!=") and lt.kind == "list" and lt == rt and lt.args[0] == STRING:
                # element-wise equality of String lists (a generated, verified helper over the byte views)
                name = "m2v_seq_eq_MString"
                self.simd_helper((name, f"""pub fn {name}(a: &[MString], b: &[MString]) -> (r: bool)
    ensures r == (views(a@) == views(b@)),
{{
    proof {{ lemma_views_len(a@); lemma_views_len(b@); }}
    if a.len() != b.len() {{
        return false;
    }}
    let mut i: usize = 0;
    while i < a.len()
        invariant i <= a@.len(), a@.len() == b@.len(), views(a@).len() == a@.len(), views(b@).len() == b@.len(),
            forall|j: int| 0 <= j < i ==> views(a@)[j] == views(b@)[j],
        decreases a.len() - i,
    {{
        if !mstr_eq(&a[i], &b[i]) {{
            proof {{ lemma_views_index(a@, i as int); lemma_views_index(b@, i as int); }}
            return false;
        }}
        proof {{ lemma_views_index(a@, i as int); lemma_views_index(b@, i as int); }}
        i = i + 1;
    }}
    proof {{ assert(views(a@) =~= views(b@)); }}
    true
}}
"""))
                la, ra = f"({lcode}).as_slice()", f"({rcode}).as_slice()"
                parts.append(f"{name}({la}, {ra})" if op == "==" else f"!{name}({la}, {ra})")
            elif not ctx.in_spec and op in ("==", "!=") and not lt.trivial:
                raise err(e.span, f"`{op}` on {lt} in executable code")
            elif ctx.in_spec and op in ("==", "!=") and lt.kind in ("seq", "map", "sset") and lt == rt:
                # collections compare by contents (deep: nested lists by their elements' contents)
                lv, rv = self.deep_view(lcode, lt), self.deep_view(rcode, rt)
                parts.append(f"{lv} =~~= {rv}" if op == "==" else f"!({lv} =~~= {rv})")
            else:
                parts.append(f"{lcode} {op} {rcode}")
            if len(e.ops) > 1 and not ctx.in_spec and not isinstance(right_e, (A.Name, A.IntLit)):
                raise err(right_e.span, "chained comparison with a complex middle operand (bind it to a variable)")
            left_e = right_e
            lcode, lt = rcode, rt
        if len(parts) == 1:
            return f"({parts[0]})", BOOL
        return "(" + " && ".join(f"({p})" for p in parts) + ")", BOOL

    def deep_view(self, code: str, t: RType, depth: int = 0) -> str:
        """A Seq of Lists as a Seq of Seqs (all the way down), so `=~~=` compares contents."""
        if t.kind == "seq" and t.args and t.args[0].kind in ("list", "array"):
            et = t.args[0]
            v = f"m2v_dv{depth}"
            inner = self.deep_view(f"{v}@", seq_of(et.args[0]), depth + 1)
            return f"{code}.map_values(|{v}: {et.rust()}| {inner})"
        return code

    def contains_helper(self, ct: RType) -> str:
        """`m2v_contains_*(xs, x)`: Mojo's `x in xs` (element equality), with the exact specification."""
        et = ct.args[0]
        name = "m2v_contains_" + re.sub(r"[^A-Za-z0-9]", "_", ct.rust())
        if name in self.simd_fns:
            return name
        if et == STRING:
            sig = f"fn {name}(v: &{ct.rust()}, x: &MString) -> (r: bool)\n    ensures r == views(v@).contains(x@),\n"
            test = "mstr_eq(&v[i], x)"
            elem = "v@[j]@"
            hint = "proof { lemma_views_index(v@, i as int); assert(views(v@)[i as int] == x@); }"
            inv = f"forall|j: int| 0 <= j < i ==> #[trigger] views(v@)[j] != x@"
            post = "proof { assert forall|j: int| 0 <= j < views(v@).len() implies #[trigger] views(v@)[j] != x@ by { lemma_views_len(v@); } }"
            pre = "proof { lemma_views_len(v@); }"
            extra = "proof { lemma_views_index(v@, i as int); }"
        else:
            sig = f"fn {name}(v: &{ct.rust()}, x: {et.rust()}) -> (r: bool)\n    ensures r == v@.contains(x),\n"
            test = "v[i] == x"
            hint = "proof { assert(v@[i as int] == x); }"
            inv = "forall|j: int| 0 <= j < i ==> #[trigger] v@[j] != x"
            post = ""
            pre = ""
            extra = ""
        body = (f"{{\n    {pre}\n    let mut i: usize = 0;\n    while i < v.len()\n        invariant i <= v@.len(), {inv},\n"
                f"        decreases v.len() - i,\n    {{\n        {extra}\n        if {test} {{ {hint} return true; }}\n"
                f"        i = i + 1;\n    }}\n    {post}\n    false\n}}\n")
        self.simd_fns[name] = sig + body
        return name

    def membership(self, e: A.Compare, ctx: Ctx) -> tuple[str, RType]:
        st_ = self.peek_type(e.comparators[0], ctx)
        if st_ is not None and st_.kind == "struct" and st_.name in self.structs \
                and "__contains__" in self.structs[st_.name].methods \
                and isinstance(e.left, (A.Name, A.IntLit, A.StrLit, A.BoolLit)):
            # `x in s` on a struct with `__contains__` (a user or opaque stdlib struct): the method
            call = A.Call(e.span, A.Attribute(e.span, e.comparators[0], "__contains__"), [e.left])
            code, _ = self.expr(call, ctx)
            return (f"!({code})" if e.ops[0] == "not in" else code), BOOL
        if st_ is not None and st_.kind == "tuple" and self._effect_free(e.left) and self._effect_free(e.comparators[0]):
            # `x in t` on a Tuple: some element equals x (Tuple.__contains__)
            lt_ = self.peek_type(e.left, ctx)
            ks = [k for k, x in enumerate(st_.args) if x == lt_]
            if lt_ is None or not ks or len(ks) != len(st_.args):
                # (a tuple of mixed element types: which elements Mojo compares is not modeled)
                raise err(e.span, f"`in` of {lt_} in {st_}")
            sp_ = e.span
            alts: list[A.Expr] = [A.Compare(sp_, A.Subscript(sp_, e.comparators[0], [A.IntLit(sp_, k)]), ["=="], [e.left])
                                  for k in ks]
            code, _ = self.expr(alts[0] if len(alts) == 1 else A.BoolOp(sp_, "or", alts), ctx)
            return (f"!({code})" if e.ops[0] == "not in" else f"({code})"), BOOL
        if not ctx.in_spec and self.is_span_expr(e.comparators[0], ctx):
            return self.span_contains(e, ctx)
        coll, ct = self.expr(e.comparators[0], ctx)
        if ct.kind in ("string", "sstr"):
            sub, st = self.expr(e.left, ctx)
            if st.kind not in ("string", "sstr"):
                raise err(e.span, f"`in` of {st} in a String")
            # Mojo: `t in s` is `s.find(t) != -1`
            code = f"(mojo_find({coll}, {sub}, 0int) != -1int)" if ctx.in_spec \
                else f"(mstr_find(&{coll}, &{sub}, 0i64) != -1i64)"
            return (f"!{code}" if e.ops[0] == "not in" else code), BOOL
        if ct.kind == "seq" and ctx.in_spec:
            # `x in xs` for a List/Array in a spec: Seq containment
            et = ct.args[0]
            key = self.spec_coerce(e.left, ctx, et) if et.is_integral else self.expr(e.left, ctx, want=et)[0]
            code = f"{coll}.contains({key})"
            return (f"!({code})" if e.ops[0] == "not in" else f"({code})"), BOOL
        if ct.kind == "tmap" and ctx.in_spec:
            kt = ct.args[0]
            key = self.spec_coerce(e.left, ctx, kt) if kt.is_integral else self.expr(e.left, ctx, want=kt)[0]
            code = f"{coll}.contains_key({key})"
            return (f"!({code})" if e.ops[0] == "not in" else f"({code})"), BOOL
        if not ctx.in_spec and ct.kind in ("list", "array") and (ct.args[0].is_int or ct.args[0] == BOOL
                                                                  or ct.args[0] == STRING):
            # `x in xs` on a List/Array: a generated, verified linear search
            et = ct.args[0]
            key, kt = self.expr(e.left, ctx, want=et)
            if kt != et and not (et == STRING and kt.kind == "string"):
                raise err(e.span, f"`in` of {kt} in {ct}")
            name = self.contains_helper(ct)
            ref = coll if coll.startswith("&") else f"&{coll}"
            code = f"{name}({ref}, {'&' if et == STRING else ''}{key})"
            return (f"!{code}" if e.ops[0] == "not in" else code), BOOL
        if ct.kind not in ("dict", "set", "map", "sset"):
            raise err(e.span, f"`in` on {ct} (Dict and Set only; List/Array in specs)")
        if ctx.in_spec and (ct.args[0].is_int or ct.args[0] in (SPECINT, SPECNAT)):
            key, kt = self.spec_coerce(e.left, ctx, ct.args[0]), ct.args[0]  # keys are the exec integer type
        else:
            key, kt = self.expr(e.left, ctx, want=ct.args[0], consume=ct.args[0] == STRING and not ctx.in_spec)
        if ctx.in_spec:
            code = f"{coll}.contains_key({key})" if ct.kind == "map" else f"{coll}.contains({key})"
        else:
            if kt != ct.args[0]:
                raise err(e.span, f"key {kt} for {ct}")
            tmp = ctx.fresh("key")
            code = (f"{{ let {tmp}: {kt.rust()} = {key}; {coll}." +
                    ("contains_key" if ct.kind == "dict" else "contains") + f"(&{tmp}) }}")
        return (f"!({code})" if e.ops[0] == "not in" else f"({code})"), BOOL

    def struct_order(self, a: A.Expr, b: A.Expr, t: RType, op: str, ctx: Ctx, sp: Span) -> str:
        """`<` / `<=` / `>` / `>=` on structs: the user's method, or Comparable's default from `__lt__`
        (std/builtin/comparable.mojo: `a > b` is `b < a`, `a <= b` is `not b < a`, `a >= b` is `not a < b`)."""
        info = self.structs[t.name]
        name = {"<": "__lt__", "<=": "__le__", ">": "__gt__", ">=": "__ge__"}[op]
        if name in info.methods:
            code, rt = self.method_call(info, name, a, [b], [], ctx, sp)
        elif "__lt__" in info.methods and "Comparable" in info.traits:
            if not (self._effect_free(a) and self._effect_free(b)):
                a, b = self.hoist_operands([a, b], ctx, sp)
            x, y, neg = {"<": (a, b, False), ">": (b, a, False), "<=": (b, a, True), ">=": (a, b, True)}[op]
            code, rt = self.method_call(info, "__lt__", x, [y], [], ctx, sp)
            code = f"!({code})" if neg else code
        else:
            raise err(sp, f"`{t.name}` has no `{name}`")
        if rt != BOOL:
            raise err(sp, f"`{t.name}.{name}` must return Bool")
        return code

    def hoist_operands(self, xs: list[A.Expr], ctx: Ctx, sp: Span) -> list[A.Expr]:
        """Evaluate operands in order into temporaries, so the translation may read them more than once or in
        another order. Not inside a condition's later operand (`a and f() < g()`), where they might not run."""
        if ctx.no_hoist:
            raise err(sp, "an operand with effects inside a condition (bind it to a variable first)")
        out: list[A.Expr] = []
        for x in xs:
            if self._effect_free(x):
                out.append(x)  # read where it is used: no effect to order
                continue
            c, xt = self.expr(x, ctx, consume=True)
            tmp = ctx.fresh("cmp")
            ctx.pre.append((f"let {tmp}: {xt.rust()} = {c};", sp))
            ctx.declare(tmp, Var(tmp, xt, "local", mutable=False))
            out.append(A.Name(sp, tmp))
        return out

    def struct_eq(self, a: A.Expr, b: A.Expr, t: RType, op: str, ctx: Ctx, sp: Span) -> str:
        """Executable `==` on structs calls the user's `__eq__` (P28)."""
        info = self.structs[t.name]
        # Mojo does not derive `!=` from `__eq__` (observed): each operator needs its own method.
        name = "__ne__" if op == "!=" else "__eq__"
        equatable = bool(info.traits & {"Equatable", "Comparable"})  # Comparable refines Equatable
        if name == "__ne__" and name not in info.methods and "__eq__" in info.methods and equatable:
            # Equatable's default `__ne__` is `not self.__eq__(other)`
            code, rt = self.method_call(info, "__eq__", a, [b], [], ctx, sp)
            if rt != BOOL:
                raise err(sp, "`__eq__` must return Bool")
            return f"!({code})"
        if "__eq__" not in info.methods and equatable and info.fields and not (
                self._effect_free(a) and self._effect_free(b)) and not ctx.in_spec:
            a, b = self.hoist_operands([a, b], ctx, sp)  # `p == Point(1, 1)`: each operand once, in order
        if "__eq__" not in info.methods and equatable and info.fields \
                and self._effect_free(a) and self._effect_free(b):
            # Equatable's default `__eq__` (std/builtin/comparable.mojo): every field equal, in declaration order
            cmp = A.BoolOp(sp, "and", [A.Compare(sp, A.Attribute(sp, a, f), ["=="], [A.Attribute(sp, b, f)])
                                       for f, _ in info.fields])
            code, _ = self.expr(cmp if len(info.fields) > 1 else cmp.values[0], ctx)
            return f"!({code})" if op == "!=" else code
        if name not in info.methods:
            raise err(sp, f"`{t.name}` has no `{name}`")
        code, rt = self.method_call(info, name, a, [b], [], ctx, sp)
        if rt != BOOL:
            raise err(sp, f"`{t.name}.{name}` must return Bool")
        return code
