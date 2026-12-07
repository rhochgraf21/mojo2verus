"""Emitter mixin: Optional, Variant, vectorize, SIMD, floats, String, Dict and Set, tuples, Lists and Arrays."""

from __future__ import annotations

import re
from dataclasses import replace
from typing import Optional

from .. import lifetimes, ast as A
from ..build import build_module
from ..parse import Span
from ..types import (BOOL, BYTE, CODEPOINT, ERROR, INT, SPECINT, SSTR, STRING, UNIT, WRITER, RType, array_of,
                     list_of, optional_of, seq_of, simd_of, tuple_of)
from .. import simd_rs
from .common import (Ctx, FnRef, FnSig, TranslateError, Var, _spec_wrap, err, rname, rust_str)


class ValuesMixin:
    # ------------------------------------------------------------- Optional

    def optional_ctor(self, e: A.Call, ctx: Ctx) -> tuple[str, RType]:
        p = e.params[0]
        if not isinstance(p, (A.Name, A.Subscript)):
            raise err(e.span, "Optional[T] needs a type")
        t = optional_of(self.resolve_type(self.type_from_expr(p)))
        if not e.args or (len(e.args) == 1 and isinstance(e.args[0], A.NoneLit)):
            return f"Option::<{t.args[0].rust()}>::None", t
        if len(e.args) == 1:
            if ctx.in_spec and t.args[0].is_integral:
                return f"Some({self.spec_coerce(e.args[0], ctx, t.args[0])})", t  # the payload at its exec type
            code, at = self.expr(e.args[0], ctx, want=t.args[0], consume=True)
            if at != t.args[0]:
                raise err(e.span, f"Optional[{t.args[0]}]({at})")
            return f"Some({code})", t
        raise err(e.span, "Optional[T](...) takes at most one argument")

    def optional_method(self, f: A.Attribute, recv: str, ot: RType, e: A.Call, ctx: Ctx) -> tuple[str, RType]:
        inner = ot.args[0]
        if f.attr in ("value", "unsafe_value") and not e.args:
            # (unsafe_value does not check in Mojo; here it is value(): non-emptiness is an obligation)
            if ctx.in_spec:
                return (f"({recv}->Some_0 as int)" if inner.is_int else f"{recv}->Some_0"), \
                    (SPECINT if inner.is_int else inner)
            if inner == STRING:
                # a copy of the String; Mojo aborts on an empty Optional, so it must be proved non-empty
                return (f"(match &{recv} {{ Some(m2v_v) => m2v_v.m2v_copy(), None => {{ proof {{ assert(false); }} "
                        f"MString::empty() }} }})"), inner
            if not inner.trivial and not self.is_copy_type(inner):
                if not self._copyable_field(inner) or inner.kind not in ("struct", "list", "variant"):
                    raise err(e.span, f"Optional.value() of {inner}")
                # a copy of the payload (copy initializers have no effects, so copying is not observable)
                return (f"(match &{recv} {{ Some(m2v_v) => {self.copy_expr(inner, '(*m2v_v)')}, None => {{ proof {{ "
                        f"assert(false); }} unreached() }} }})"), inner
            # Mojo aborts on an empty Optional; Verus requires proving it is Some.
            return f"{recv}.unwrap()", inner
        if f.attr == "or_else" and len(e.args) == 1:
            if ctx.in_spec:
                if inner.is_int:
                    d = self.spec_coerce(e.args[0], ctx, SPECINT)
                    return f"(if {recv} is Some {{ ({recv}->Some_0 as int) }} else {{ {d} }})", SPECINT
                d, _ = self.expr(e.args[0], ctx)
                return f"(if {recv} is Some {{ {recv}->Some_0 }} else {{ {d} }})", inner
            if inner == STRING:
                # a copy of the payload, or of the default (copies are not observable)
                d, dt = self.expr(e.args[0], ctx, want=inner)
                if dt.kind != "string":
                    raise err(e.span, f"or_else({dt}) on {ot}")
                tmp = ctx.fresh("o")
                return f"(match &{recv} {{ Some({tmp}) => {tmp}.m2v_copy(), None => {d} }})", inner
            if not inner.trivial:
                raise err(e.span, "Optional.or_else() of a non-trivial payload (phase 3)")
            d, dt = self.expr(e.args[0], ctx, want=inner)
            if dt != inner:
                raise err(e.span, f"or_else({dt}) on {ot}")
            tmp = ctx.fresh("o")
            return f"(match {recv} {{ Some({tmp}) => {tmp}, None => {d} }})", inner
        raise err(e.span, f"Optional.{f.attr}")

    # ------------------------------------------------------------- Variant

    # ------------------------------------------------------------- vectorize (Phase 4b)

    def instantiate_body(self, tmpl: A.FuncDef, width: int, ctx: Ctx, sp: Span) -> FnRef:
        """One width instance of a `def body[width: Int](i: Int) {caps}` nested function."""
        if len(tmpl.metaparams) != 1 or tmpl.metaparams[0].kind.name != "Int":
            raise err(sp, "a vectorize body takes exactly one compile-time Int parameter (the width)")
        if len(tmpl.params) != 1 or tmpl.params[0].type is None or tmpl.params[0].type.name != "Int":
            raise err(sp, "a vectorize body takes one Int argument (the index)")
        if tmpl.ret is not None or tmpl.raises:
            raise err(sp, "a vectorize body returns nothing and does not raise")
        ctx.cvals.append({tmpl.metaparams[0].name: width})
        try:
            f = replace(tmpl, metaparams=[], name=f"{tmpl.name}_w{width}",
                        specs=replace(tmpl.specs, invariants=[]))
            return self.lift(f, tmpl.captures or [], ctx, sp)
        finally:
            ctx.cvals.pop()

    def vectorize_stmt(self, e: A.Call, ctx: Ctx, sp: Span) -> None:
        """`vectorize[w](n, body)`: body[w](0), body[w](w), ... below align_down(n, w), then body[1](i) for the
        tail, in increasing order (stdlib backend/vectorize.mojo; the same for any unroll_factor).

        The two loops get the body's `@invariant(...)`, in which the body's index argument names the next
        index to process; the body's `@requires` must follow from it."""
        pos = [p for p in e.params if not isinstance(p, A.KwArg)]
        kws = {p.name: p.value for p in e.params if isinstance(p, A.KwArg)}
        if len(pos) != 1 or set(kws) - {"unroll_factor"} or len(e.args) != 2 or e.kwargs:
            raise err(sp, "vectorize[width(, unroll_factor=k)](size, body)")
        w = self.const_eval(pos[0])
        uf = self.const_eval(kws["unroll_factor"]) if "unroll_factor" in kws else 1
        if isinstance(w, bool) or w <= 0 or isinstance(uf, bool) or uf <= 0:
            raise err(sp, "vectorize width and unroll_factor must be positive integers")
        body = e.args[1]
        bv = ctx.lookup(body.id) if isinstance(body, A.Name) else None
        if bv is None or bv.conv != "genfn":
            raise err(sp, "vectorize's body must be a nested `def body[width: Int](i: Int)`")
        tmpl: A.FuncDef = getattr(bv, "template")
        idx = tmpl.params[0].name if tmpl.params else "i"
        size, st = self.expr(e.args[0], ctx, want=INT)
        if st != INT:
            raise err(sp, "vectorize size must be Int")
        wide = self.instantiate_body(tmpl, w, ctx, sp)
        one = self.instantiate_body(tmpl, 1, ctx, sp) if w != 1 else wide
        n, end, k = ctx.fresh("n"), ctx.fresh("end"), ctx.fresh("k")
        self.line("{", sp)
        self.indent += 1
        self.line(f"let {n}: i64 = {size};", sp)
        self.line(f"proof {{ assert({n} >= 0); }}  // Mojo: assert size >= 0", sp)
        self.line(f"let {end}: i64 = ({n} / {w}i64) * {w}i64;", sp)
        ctx.scopes.append({idx: Var(k, INT, "loopvar", mutable=False)})
        try:
            user = self.clause_codes(tmpl.specs.invariants, ctx, "invariant")
        finally:
            ctx.scopes.pop()
        self.line(f"let mut {k}: i64 = 0;", sp)
        for lo_inv, cond, step, fr, dec in (
                ([f"0 <= {k} <= {end}", f"{k} % {w} == 0"], f"{k} < {end}", w, wide, f"{end} - {k}"),
                ([f"{end} <= {k} <= {n}"], f"{k} < {n}", 1, one, f"{n} - {k}")):
            self.line(f"while {cond}", sp)
            self.line("    invariant")
            for c in lo_inv + [f"{end} <= {n}", f"{end} % {w} == 0", f"{n} - {end} < {w}"]:
                self.line(f"        {c},")
            for c, csp in user:
                self.line(f"        {c},", csp)
            self.line(f"    decreases {dec},")
            self.line("{")
            self.indent += 1
            ctx.scopes.append({k: Var(k, INT, "loopvar", mutable=False)})
            try:
                code, _ = self.call_fnref(fr, A.Call(sp, A.Name(sp, idx), [A.Name(sp, k)]), ctx)
            finally:
                ctx.scopes.pop()
            self.line(f"{code};", sp)
            self.line(f"{k} = {k} + {step};", sp)
            self.indent -= 1
            self.line("}")
        self.indent -= 1
        self.line("}")

    # ------------------------------------------------------------- SIMD (Phase 4b)

    # ------------------------------------------------------------- floats (Phase 4c: opaque values)

    def float_lit(self, e: A.FloatLit, want: Optional[RType], ctx: Ctx) -> tuple[str, RType]:
        if ctx.in_spec:
            raise err(e.span, "floats in specifications (float values are opaque to Verus)")
        t = want if want is not None and want.kind == "float" else RType("float", "Float64")
        v = float(e.text)
        if v != v or v in (float("inf"), float("-inf")):
            raise err(e.span, "float literal out of range")
        text = repr(v)
        if "e" not in text and "." not in text:
            text += ".0"
        return f"{text}{t.rust()}", t

    @staticmethod
    def literal_fraction(e: A.Expr):  # -> Optional[Fraction]
        """The exact value of a float/int literal expression: Mojo evaluates FloatLiteral arithmetic exactly at
        compile time (`3.0 * (4.0 / 3.0 - 1.0)` is 1.0), rounding only when the value becomes a Float64/Float32."""
        from fractions import Fraction
        if isinstance(e, A.FloatLit):
            try:
                return Fraction(e.text.replace("_", ""))
            except ValueError:
                return None
        if isinstance(e, A.IntLit):
            return Fraction(e.value)
        if isinstance(e, A.UnaryOp) and e.op in "-+":
            v = ValuesMixin.literal_fraction(e.operand)
            return None if v is None else (-v if e.op == "-" else v)
        if isinstance(e, A.BinOp) and e.op in ("+", "-", "*", "/"):
            a, b = ValuesMixin.literal_fraction(e.left), ValuesMixin.literal_fraction(e.right)
            if a is None or b is None or (e.op == "/" and b == 0):
                return None
            return {"+": a + b, "-": a - b, "*": a * b, "/": a / b if b else None}[e.op]
        return None

    @staticmethod
    def round_fraction(v, bits: int) -> Optional[str]:
        """Rust literal text of the float nearest to `v` (ties to even), or None if it overflows."""
        import math
        import struct
        try:
            x = float(v)  # correctly rounded to f64
        except OverflowError:
            return None
        if math.isinf(x):
            return None
        if bits == 32:
            from fractions import Fraction
            f = struct.unpack("f", struct.pack("f", x))[0] if abs(x) < 3.4028235677973366e38 else None
            if f is None:
                return None
            # f32 neighbors of the f64-rounded value; pick the one nearest to the exact value (no double rounding)
            bits_f = struct.unpack("I", struct.pack("f", f))[0]
            cands = [struct.unpack("f", struct.pack("I", (bits_f + d) & 0xFFFFFFFF))[0] for d in (-1, 0, 1)]
            cands = [c for c in cands if not math.isinf(c) and not math.isnan(c)]
            best = min(cands, key=lambda c: (abs(Fraction(c) - v),
                                             struct.unpack("I", struct.pack("f", c))[0] & 1))
            x = best
        text = repr(x)
        if "e" not in text and "." not in text and "inf" not in text:
            text += ".0"
        return text

    def float_binop(self, e: A.BinOp, lt: Optional[RType], rt: Optional[RType], ctx: Ctx) -> tuple[str, RType]:
        ft = lt if lt is not None and lt.kind == "float" else rt
        assert ft is not None
        lit = self.literal_fraction(e)
        if lit is not None:
            text = self.round_fraction(lit, 32 if ft.rust() == "f32" else 64)
            if text is None:
                raise err(e.span, "float literal expression out of range")
            return f"{text}{ft.rust()}", ft  # folded exactly, rounded once (as Mojo's FloatLiteral)
        if e.op not in ("+", "-", "*", "/", "**", "//"):
            raise err(e.span, f"`{e.op}` on {ft} (floats support + - * / // **)")

        def side(x: A.Expr) -> str:
            if isinstance(x, A.IntLit):
                return self.float_lit(A.FloatLit(x.span, str(x.value)), ft, ctx)[0]  # an integer literal converts
            c, t = self.expr(x, ctx, want=ft)
            if t != ft:
                raise err(x.span, f"{t} where {ft} is expected (Mojo has no implicit conversion)")
            return c
        l, r = side(e.left), side(e.right)
        if e.op == "//":
            return f"mojo_ffloordiv_{ft.rust()}({l}, {r})", ft
        if e.op == "**":
            return f"mojo_fpow_{ft.rust()}({l}, {r})", ft  # Mojo's `_powf_scalar` (integral exponents exactly)
        return f"({l} {e.op} {r})", ft

    def ghost_type(self, e: A.Expr, ctx: Ctx) -> Optional[RType]:
        """The type of `e` read as a spec (ghost state is not readable as an executable value)."""
        saved = (ctx.in_spec, ctx.spec_clause)
        ctx.in_spec, ctx.spec_clause = True, ctx.spec_clause or "assert"
        try:
            return self.peek_type(e, ctx)
        finally:
            ctx.in_spec, ctx.spec_clause = saved

    def peek_type(self, e: A.Expr, ctx: Ctx) -> Optional[RType]:
        saved_pre, saved_tmp, saved_pend, saved_dl = list(ctx.pre), ctx.tmp, dict(ctx.pending), list(ctx.dlive)
        saved_freed = set(ctx.freed)
        self._peeking += 1
        try:
            return self.expr(e, ctx)[1]
        except TranslateError:
            return None
        finally:
            self._peeking -= 1
            ctx.pre, ctx.tmp, ctx.pending = saved_pre, saved_tmp, saved_pend
            ctx.dlive[:] = saved_dl
            ctx.freed.clear()
            ctx.freed.update(saved_freed)

    def splat(self, code: str, vt: RType, ctx: Ctx) -> str:
        return f"{self.simd_helper(simd_rs.splat(vt.args[0].rust(), int(vt.name)))}({code})"

    def simd_convert(self, code: str, src: RType, dst: RType, sp: Span) -> str:
        """Lane-wise conversion between SIMD element types, each lane as the scalar conversion does."""
        s, d, w = src.args[0], dst.args[0], int(src.name)
        if s == d:
            return code
        if s == BOOL or d == BOOL:
            raise err(sp, f"converting {src} to {dst}")
        if s.kind == "float" and d.kind == "float":
            lane = lambda k: f"(a[{k}] as {d.rust()})"  # round to nearest (fptrunc / fpext)
        elif d.kind == "float":
            lane = lambda k: f"(a[{k}] as {d.rust()})"  # sitofp / uitofp: round to nearest
        elif s.kind == "float":
            if d.int_info.bits > 64:
                raise err(sp, f"converting {src} to {dst}")
            lane = lambda k: f"mojo_f2i_{s.rust()}_{d.rust()}(a[{k}])"
        else:
            lane = lambda k: (f"mojo_cast_{s.rust()}_{d.rust()}(a[{k}])" if s.rust() != d.rust() else f"a[{k}]")
        name = f"simd_conv_{s.rust()}_{d.rust()}_{w}"
        body = "[" + ", ".join(lane(k) for k in range(w)) + "]"
        if s.kind != "float" and d.kind != "float":
            ens = f"    ensures forall|k: int| 0 <= k < {w} ==> #[trigger] r@[k] as int == " \
                  f"{_spec_wrap(d)}(a@[k] as int),\n"
            code_fn = f"pub fn {name}(a: [{s.rust()}; {w}]) -> (r: [{d.rust()}; {w}])\n{ens}{{\n    let r = {body};\n" \
                      f"    proof {{ assert(forall|k: int| 0 <= k < {w} ==> #[trigger] r@[k] as int == " \
                      f"{_spec_wrap(d)}(a@[k] as int)); }}\n    r\n}}\n"
        else:
            code_fn = f"#[verifier::external_body]\npub fn {name}(a: [{s.rust()}; {w}]) -> [{d.rust()}; {w}] {{\n    {body}\n}}\n"
        return f"{self.simd_helper((name, code_fn))}({code})"

    def lane_value(self, x: A.Expr, et: RType, ctx: Ctx) -> tuple[str, RType]:
        """A lane value of type `et` (an integer literal converts to a float lane)."""
        if et.kind == "float" and isinstance(x, A.IntLit):
            return self.float_lit(A.FloatLit(x.span, str(x.value)), et, ctx)
        if et.kind == "float" and isinstance(x, A.UnaryOp) and x.op == "-" and isinstance(x.operand, A.IntLit):
            return self.float_lit(A.FloatLit(x.span, str(-x.operand.value)), et, ctx)
        return self.expr(x, ctx, want=et)

    def simd_operand(self, x: A.Expr, vt: RType, ctx: Ctx) -> str:
        """A vector operand, or a scalar / literal broadcast to every lane (as Mojo does)."""
        code, t = self.lane_value(x, vt.args[0], ctx) if not isinstance(x, A.Name) else self.expr(x, ctx)
        if t == vt:
            return code
        if t == vt.args[0]:
            return self.splat(code, vt, ctx)
        raise err(x.span, f"{t} where {vt} is expected")

    def simd_ctor(self, vt: RType, e: A.Call, ctx: Ctx) -> tuple[str, RType]:
        if ctx.in_spec:
            raise err(e.span, "constructing a SIMD value in a spec")
        if e.kwargs:
            raise err(e.span, "SIMD(...) keyword arguments")
        w, et = int(vt.name), vt.args[0]
        if not e.args:
            zero = "false" if et == BOOL else f"0.0{et.rust()}" if et.kind == "float" else f"0{et.rust()}"
            return f"[{', '.join([zero] * w)}]", vt
        if len(e.args) == 1:
            at = self.peek_type(e.args[0], ctx)
            if at == vt:
                return self.expr(e.args[0], ctx)  # `SIMD[dt, w](v)` of the same type: a copy (vectors are values)
            if at is not None and at.kind == "simd" and at != vt and int(at.name) == w:
                code, _ = self.expr(e.args[0], ctx)
                return self.simd_convert(code, at, vt, e.span), vt  # `SIMD[dt, w](v)`: a lane-wise conversion
        codes = []
        for a in e.args:
            c, t = self.lane_value(a, et, ctx)
            if t != et:
                raise err(a.span, f"SIMD lane {t}, expected {et}")
            codes.append(c)
        if len(codes) == 1:
            return self.splat(codes[0], vt, ctx), vt
        if len(codes) != w:
            raise err(e.span, f"{vt} takes 1 or {w} values")
        return f"[{', '.join(codes)}]", vt

    def simd_binop(self, e: A.BinOp, lt: Optional[RType], rt: Optional[RType], ctx: Ctx) -> tuple[str, RType]:
        vt = lt if lt is not None and lt.kind == "simd" else rt
        assert vt is not None
        l = self.simd_operand(e.left, vt, ctx)
        r = self.simd_operand(e.right, vt, ctx)
        et = vt.args[0]
        w = int(vt.name)
        if et.kind == "float":
            if e.op not in simd_rs.FLOAT_ARITH:
                raise err(e.span, f"`{e.op}` on {vt} (float lanes support + - * /)")
            return f"{self.simd_helper(simd_rs.fbinop(e.op, et.rust(), w))}({l}, {r})", vt
        if et == BOOL:
            if e.op not in simd_rs.BITS:
                raise err(e.span, f"`{e.op}` on {vt}")
            return f"{self.simd_helper(simd_rs.binop(e.op, 'bool', None, w, False))}({l}, {r})", vt
        if e.op not in simd_rs.ARITH and e.op not in simd_rs.BITS and e.op not in simd_rs.SHIFTS:
            raise err(e.span, f"`{e.op}` on {vt}")
        wrapping = ctx.wrapping and e.op in simd_rs.ARITH
        return f"{self.simd_helper(simd_rs.binop(e.op, et.rust(), et.int_info, w, wrapping))}({l}, {r})", vt

    def simd_method(self, f: A.Attribute, recv: str, vt: RType, e: A.Call, ctx: Ctx) -> tuple[str, RType]:
        sp = e.span
        a = f.attr
        et, w = vt.args[0], int(vt.name)
        if e.kwargs:
            raise err(sp, f"SIMD.{a} keyword arguments")
        if ctx.in_spec:
            if a == "reduce_add" and et.is_int and not e.args:
                return "(" + " + ".join(f"{recv}[{k}] as int" for k in range(w)) + ")", SPECINT
            if a in ("reduce_and", "reduce_or") and et == BOOL and not e.args:
                return "(" + (" && " if a == "reduce_and" else " || ").join(f"{recv}[{k}]" for k in range(w)) + ")", BOOL
            raise err(sp, f"SIMD.{a} in a spec (state lane facts with v[i])")
        if a == "cast" and not e.args and len(e.params) == 1:
            dt = self.dtype(self.type_from_expr(e.params[0]))
            return self.simd_convert(recv, vt, simd_of(dt, w), sp), simd_of(dt, w)
        if et.kind == "float":
            if a in simd_rs.CMPS and len(e.args) == 1:
                other = self.simd_operand(e.args[0], vt, ctx)
                return f"{self.simd_helper(simd_rs.fcompare(a, et.rust(), w))}({recv}, {other})", simd_of(BOOL, w)
            if a in ("reduce_add", "reduce_mul", "reduce_max", "reduce_min") and not e.args:
                return f"{self.simd_helper(simd_rs.freduce(a[7:], et.rust(), w))}({recv})", et
            if a == "copy" and not e.args:
                return recv, vt
            if a not in ("shift_left", "shift_right", "rotate_left", "rotate_right", "reversed"):
                raise err(sp, f"SIMD.{a} on float lanes is not modeled")
        if a in simd_rs.CMPS and len(e.args) == 1:
            if et == BOOL and a not in ("eq", "ne"):
                raise err(sp, f"SIMD.{a} on Bool lanes")
            other = self.simd_operand(e.args[0], vt, ctx)
            return f"{self.simd_helper(simd_rs.compare(a, et.rust(), w))}({recv}, {other})", simd_of(BOOL, w)
        if a in ("reduce_and", "reduce_or") and et == BOOL and not e.args:
            return f"{self.simd_helper(simd_rs.reduce(a[7:], 'bool', None, w, False))}({recv})", BOOL
        if a in ("reduce_mul", "reduce_add") and et.is_int and not e.args and (a == "reduce_mul" or et.int_info.bits == 128):
            gen = simd_rs.reduce_fold(a[7:], et.rust(), et.int_info, w, ctx.wrapping)
            return f"{self.simd_helper(gen)}({recv})", et
        if a in ("reduce_add", "reduce_max", "reduce_min") and et.is_int and not e.args:
            gen = simd_rs.reduce(a[7:], et.rust(), et.int_info, w, ctx.wrapping and a == "reduce_add")
            return f"{self.simd_helper(gen)}({recv})", et
        if a in ("shift_left", "shift_right", "rotate_left", "rotate_right") and not e.args and len(e.params) == 1:
            n = self.const_eval(e.params[0])
            if isinstance(n, bool) or not 0 <= n <= w:
                raise err(sp, f"{a}[n] needs 0 <= n <= {w}")
            kind = {"shift_left": "shl", "shift_right": "shr", "rotate_left": "rotl", "rotate_right": "rotr"}[a]
            return f"{self.simd_helper(simd_rs.shuffle(kind, n, et.rust(), w))}({recv})", vt
        if a == "reversed" and not e.args:
            return f"{self.simd_helper(simd_rs.shuffle('rev', 0, et.rust(), w))}({recv})", vt
        if a == "select" and et == BOOL and len(e.args) == 2:
            at = self.peek_type(e.args[0], ctx)
            if at is None or at.kind != "simd" or int(at.name) != w:
                raise err(sp, "mask.select(a, b) needs two vectors of the mask's width")
            x = self.simd_operand(e.args[0], at, ctx)
            y = self.simd_operand(e.args[1], at, ctx)
            return f"{self.simd_helper(simd_rs.select(at.args[0].rust(), w))}({recv}, {x}, {y})", at
        if a == "copy" and not e.args:
            return recv, vt
        raise err(sp, f"SIMD.{a} is not modeled")

    # ------------------------------------------------------------- String (UTF-8 bytes, P17)

    def str_lit(self, value: str, ctx: Ctx) -> tuple[str, RType]:
        data = value.encode("utf-8")
        if ctx.in_spec:
            if not data:
                return "Seq::<u8>::empty()", SSTR
            return "seq![" + ", ".join(f"{b}u8" for b in data) + "]", SSTR
        if data not in self.str_lits:
            self.str_lits[data] = f"mstr_lit_{len(self.str_lits)}"
        return f"{self.str_lits[data]}()", STRING

    def emit_str_lit(self, data: bytes, fname: str) -> None:
        spec = "seq![" + ", ".join(f"{b}u8" for b in data) + "]" if data else "Seq::<u8>::empty()"
        self.line(f"/// {data.decode('utf-8')!r}")
        cps = len(data.decode("utf-8"))
        self.line(f"pub fn {fname}() -> (r: MString)")
        self.line(f"    ensures r@ == {spec},")
        if len(data) <= 256:
            self.line(f"        count_cp(r@) == {cps},  // the literal's codepoint count")
        ascii = all(b < 128 for b in data) and len(data) <= 64
        if ascii:
            self.line("        is_ascii(r@),")
        self.line("{")
        self.line("    let mut v: Vec<u8> = Vec::new();")
        for k, b in enumerate(data):
            self.line(f"    v.push({b}u8);")
            if (k + 1) % 16 == 0 and k + 1 < len(data):
                # an intermediate prefix, so the final extensional equality stays a short step for the solver
                pre = "seq![" + ", ".join(f"{c}u8" for c in data[:k + 1]) + "]"
                self.line(f"    proof {{ assert(v@ =~= {pre}); }}")
        self.line(f"    proof {{ assert(v@ =~= {spec}); }}")
        if len(data) <= 256:
            self.line(f"    proof {{ assert(count_cp({spec}) == {cps}) by (compute_only); }}")
        if ascii:
            self.line(f"    proof {{ assert(forall|i: int| 0 <= i < {len(data)} ==> #[trigger] v@[i] < 128); }}")
        self.line("    MString::from_bytes(v)")
        self.line("}")
        self.line("")

    def is_str_expr(self, e: A.Expr, ctx: Ctx) -> bool:
        if isinstance(e, A.StrLit):
            return True
        saved_pre, saved_tmp, saved_pend = list(ctx.pre), ctx.tmp, dict(ctx.pending)
        try:
            return self.expr(e, ctx)[1].kind in ("string", "sstr")
        except TranslateError:
            return False
        finally:
            ctx.pre, ctx.tmp, ctx.pending = saved_pre, saved_tmp, saved_pend

    @staticmethod
    def copy_or_temp(e: A.Expr, code: str) -> str:
        """An owned String: temporaries as they are, anything else copied."""
        return code if isinstance(e, (A.Call, A.StrLit, A.BinOp)) else f"{code}.m2v_copy()"

    def str_compare(self, l: str, r: str, lt: RType, rt: RType, op: str, ctx: Ctx, sp: Span) -> str:
        if lt.kind not in ("string", "sstr") or rt.kind not in ("string", "sstr"):
            raise err(sp, f"comparing {lt} with {rt}")
        if ctx.in_spec:
            if op == "==":
                return f"{l} =~= {r}"
            if op == "!=":
                return f"!({l} =~= {r})"
            lt_ = {"<": f"bytes_lt({l}, {r})", ">": f"bytes_lt({r}, {l})",
                   "<=": f"!bytes_lt({r}, {l})", ">=": f"!bytes_lt({l}, {r})"}
            return lt_[op]
        if op == "==":
            return f"mstr_eq(&{l}, &{r})"
        if op == "!=":
            return f"!mstr_eq(&{l}, &{r})"
        # Mojo: `a > b` is `b < a`, `a <= b` is `not b < a`, `a >= b` is `not a < b`
        return {"<": f"mstr_lt(&{l}, &{r})", ">": f"mstr_lt(&{r}, &{l})",
                "<=": f"!mstr_lt(&{r}, &{l})", ">=": f"!mstr_lt(&{l}, &{r})"}[op]

    def string_method(self, f: A.Attribute, recv: str, st: RType, e: A.Call, ctx: Ctx) -> tuple[str, RType]:
        sp = e.span
        a = f.attr
        if st == WRITER:
            if a not in ("write", "write_string") or e.kwargs or ctx.in_spec:
                raise err(sp, f"Writer.{a} is not modeled (write(...) is)")
            v = ctx.lookup(f.value.id) if isinstance(f.value, A.Name) else None
            buf = v.rust if v is not None and v.conv == "mut" else f"&mut {recv}"
            for x in e.args:
                self.write_value(buf, x, ctx, sp)
            return "()", UNIT
        if e.kwargs and a not in ("find", "ascii_ljust", "ascii_rjust", "ascii_center", "splitlines"):
            raise err(sp, f"String.{a} keyword arguments")
        spec = ctx.in_spec

        def str_arg(x: A.Expr) -> str:
            c, t = self.expr(x, ctx)
            if t.kind not in ("string", "sstr"):
                raise err(x.span, f"String.{a}({t})")
            return c
        if a == "splitlines" and not e.args and all(k == "keepends" for k, _ in e.kwargs) and not spec:
            kc_ = "false"
            if e.kwargs:
                kc_, kt_ = self.expr(e.kwargs[0][1], ctx)
                if kt_ != BOOL:
                    raise err(sp, f"splitlines(keepends={kt_})")
            ref = recv if recv.startswith("&") else f"&{recv}"
            return f"mstr_splitlines({ref}, {kc_})", list_of(STRING)  # (exact at run time, opaque to proofs)
        if a in ("codepoints", "codepoint_slices") and not e.args and not spec:
            # the codepoints (or each codepoint's bytes) as a List: exact at run time; proofs know the count
            fn = "mstr_codepoints" if a == "codepoints" else "mstr_codepoint_slices"
            ref = recv if recv.startswith("&") else f"&{recv}"
            return f"{fn}({ref})", list_of(CODEPOINT if a == "codepoints" else STRING)
        if a == "byte_length" and not e.args:
            return (f"({recv}.len() as int)", SPECINT) if spec else (f"{recv}.byte_length()", INT)
        if a == "count_codepoints" and not e.args:
            lit = self._lit_str(f.value)
            if lit is not None and len(lit) <= 64:
                sq = ("seq![" + ", ".join(f"{b}u8" for b in lit) + "]") if lit else "Seq::<u8>::empty()"
                n = len(lit.decode("utf-8"))
                h = f"assert(count_cp({sq}) == {n}int) by (compute_only);"
                ctx.pre.append((h if ctx.mode == "proof" else f"proof {{ {h} }}", e.span))
            return (f"count_cp({recv})", SPECINT) if spec else (f"mstr_count_codepoints(&{recv})", INT)
        if a in ("startswith", "endswith") and len(e.args) == 1:
            t = str_arg(e.args[0])
            if spec:
                return f"{'starts_with' if a == 'startswith' else 'ends_with'}({recv}, {t})", BOOL
            return f"mstr_{a}(&{recv}, &{t})", BOOL
        if a == "find" and 1 <= len(e.args) + len(e.kwargs) <= 2:
            t = str_arg(e.args[0])
            start_e = e.args[1] if len(e.args) > 1 else dict(e.kwargs).get("start")
            if set(dict(e.kwargs)) - {"start"}:
                raise err(sp, "String.find keyword arguments other than start")
            if start_e is None:
                start = "0int" if spec else "0i64"
            else:
                start, stt = self.expr(start_e, ctx, want=INT)
                if not spec and stt != INT:
                    raise err(sp, "find(start=) must be Int")
            return (f"mojo_find({recv}, {t}, {start})", SPECINT) if spec else (f"mstr_find(&{recv}, &{t}, {start})", INT)
        if a == "copy" and not e.args:
            return (recv, SSTR) if spec else (f"{recv}.m2v_copy()", STRING)
        # ---- Phase 5a: exact Mojo semantics (strings_rs.py; whitespace is Mojo's ASCII set)
        if not spec:
            self.literal_string_hint(f, e, ctx)
        if a in ("strip", "lstrip", "rstrip") and not e.args:
            # Mojo returns a StringSpan view; the source cannot change while it is live (origin checks), so a copy
            return (f"mojo_{a}({recv})", SSTR) if spec else (f"mstr_{a}(&{recv})", STRING)
        if a == "count" and len(e.args) == 1:
            t = str_arg(e.args[0])
            return (f"mojo_count({recv}, {t})", SPECINT) if spec else (f"mstr_count(&{recv}, &{t})", INT)
        if a == "replace" and len(e.args) == 2:
            t, u = str_arg(e.args[0]), str_arg(e.args[1])
            return (f"mojo_replace({recv}, {t}, {u})", SSTR) if spec else (f"mstr_replace(&{recv}, &{t}, &{u})", STRING)
        if a == "rfind" and 1 <= len(e.args) <= 2:
            t = str_arg(e.args[0])
            if len(e.args) == 2:
                start, stt = self.expr(e.args[1], ctx, want=INT)
                if not spec and stt != INT:
                    raise err(sp, "rfind(start) must be Int")
            else:
                start = "0int" if spec else "0i64"
            return (f"mojo_rfind({recv}, {t}, {start})", SPECINT) if spec else (f"mstr_rfind(&{recv}, &{t}, {start})", INT)
        if a == "split" and len(e.args) <= 1:
            if spec:
                t = str_arg(e.args[0]) if e.args else None
                return (f"mojo_split({recv}, {t})" if t else f"mojo_split_ws({recv})"), seq_of(SSTR)
            if e.args:
                t = str_arg(e.args[0])
                return f"mstr_split(&{recv}, &{t})", list_of(STRING)
            return f"mstr_split_ws(&{recv})", list_of(STRING)
        if a == "join" and len(e.args) == 1:
            xc, xt = self.expr(e.args[0], ctx, want=None if spec or not isinstance(e.args[0], A.ListLit)
                               else list_of(STRING))  # (a list literal argument is a List[String])
            if spec:
                if xt.kind != "seq" or xt.args[0].kind not in ("string", "sstr"):
                    raise err(sp, f"join({xt})")
                return (f"join_seq({recv}, views({xc}))" if xt.args[0].kind == "string" else f"join_seq({recv}, {xc})"), SSTR
            if xt != list_of(STRING):
                raise err(sp, f"join() takes a List[String], got {xt}")
            ref = xc if isinstance(e.args[0], A.Name) and (ctx.lookup(e.args[0].id) or Var("", UNIT)).conv in ("read", "mut") \
                else f"&{xc}"
            return f"mstr_join(&{recv}, {ref})", STRING
        if a in ("lower", "upper") and not e.args:
            # Mojo uses Unicode case tables: only ASCII strings are modeled (an obligation)
            up = "true" if a == "upper" else "false"
            return (f"mojo_{a}({recv})", SSTR) if spec else (f"mstr_case(&{recv}, {up})", STRING)
        if a in ("isupper", "islower") and not e.args:
            up = "true" if a == "isupper" else "false"
            return (f"mojo_{a}({recv})", BOOL) if spec else (f"mstr_is_case(&{recv}, {up})", BOOL)
        if a == "as_bytes" and not e.args:
            if spec:
                return recv, seq_of(BYTE)
            # Mojo returns an immutable Span over the bytes; its origin keeps the String unchanged while it is
            # live, so a copy of the bytes is equivalent
            return f"mojo_vec_copy(&{recv}.bytes)", list_of(BYTE)
        if a in ("removeprefix", "removesuffix") and len(e.args) == 1:
            t = str_arg(e.args[0])
            # Mojo returns a view; the source cannot change while it is live (origin checks), so a copy
            return (f"mojo_{a}({recv}, {t})", SSTR) if spec else (f"mstr_{a}(&{recv}, &{t})", STRING)
        if a in ("ascii_ljust", "ascii_rjust", "ascii_center") and 1 <= len(e.args) + len(e.kwargs) <= 2:
            kw = dict(e.kwargs)
            taken = {"width", "fillchar"}.intersection(["width", "fillchar"][:len(e.args)])
            if set(kw) - {"width", "fillchar"} or set(kw) & taken or (not e.args and "width" not in kw):
                raise err(sp, f"String.{a} arguments")
            width_e = e.args[0] if e.args else kw["width"]
            fill_e = e.args[1] if len(e.args) == 2 else kw.get("fillchar")
            fill = b" " if fill_e is None else self._lit_str(fill_e)
            if fill is None or len(fill) != 1:
                raise err(sp, f"String.{a}: the fill character must be a one-byte string literal")
            w, wt = self.expr(width_e, ctx, want=INT)
            if wt not in (INT, SPECINT):
                raise err(sp, f"String.{a} width must be Int")
            kind = {"ascii_ljust": 0, "ascii_rjust": 1, "ascii_center": 2}[a]
            if spec:
                return (f"mojo_justify({recv}, justify_start({kind}u8, {recv}.len() as int, {w}), {w}, {fill[0]}u8)",
                        SSTR)
            return f"mstr_justify(&{recv}, {kind}u8, {w}, {fill[0]}u8)", STRING
        if a == "count_graphemes" and not e.args and not spec:
            return f"mstr_count_graphemes(&{recv})", INT
        if a == "is_ascii_digit" and not e.args:
            return (f"mojo_is_ascii_digit({recv})", BOOL) if spec else (f"mstr_is_ascii_digit(&{recv})", BOOL)
        raise err(sp, f"String.{a} is not modeled")

    def strided_slice(self, base: str, bt: RType, sl: A.Slice, ctx: Ctx, sp: Span) -> tuple[str, RType]:
        """`xs[a:b:c]`: a new List of copies (List.__getitem__(StridedSlice)); the bounds are normalized and clamped
        as Slice.indices does, and a step of 0 is an obligation."""
        et = bt.args[0]
        if not et.trivial or et.kind not in ("int", "bool"):
            raise err(sp, f"strided slices of List[{et}] (integer and Bool elements are modeled)")

        def part(x: Optional[A.Expr], default: str) -> tuple[str, str]:
            if x is None:
                return "false", default
            c, t = self.expr(x, ctx, want=INT)
            if t != INT:
                raise err(x.span, f"slice bounds must be Int, got {t}")
            return "true", c
        hs, s0 = part(sl.lo, "0i64")
        he, e0 = part(sl.hi, "0i64")
        _, st = part(sl.step, "1i64")
        ref = base if base.startswith("&") else f"&{base}"
        return f"mojo_vec_strided({ref}, {hs}, {s0}, {he}, {e0}, {st})", bt

    @staticmethod
    def _lit_str(x: A.Expr) -> Optional[bytes]:
        if isinstance(x, A.StrLit):
            return x.value.encode("utf-8")
        if isinstance(x, A.Call) and isinstance(x.func, A.Name) and x.func.id == "String" and len(x.args) == 1 \
                and isinstance(x.args[0], A.StrLit) and not x.kwargs:
            return x.args[0].value.encode("utf-8")
        return None

    def literal_string_hint(self, f: A.Attribute, e: A.Call, ctx: Ctx) -> None:
        """A method on literal strings: state its result, proved by Verus's interpreter (no trust: a wrong hint
        fails to verify). Without it, the recursive specs would need unbounded unfolding."""
        recv = self._lit_str(f.value)
        args = [self._lit_str(x) for x in e.args]
        if recv is None or any(x is None for x in args) or e.kwargs or len(recv) > 64:
            return
        sq = lambda bs: ("seq![" + ", ".join(f"{b}u8" for b in bs) + "]") if bs else "Seq::<u8>::empty()"
        ws = {9, 10, 11, 12, 13, 32, 28, 29, 30}
        a = f.attr
        try:
            if a in ("strip", "lstrip", "rstrip"):
                i, j = 0, len(recv)
                if a != "rstrip":
                    while i < j and recv[i] in ws:
                        i += 1
                if a != "lstrip":
                    while j > i and recv[j - 1] in ws:
                        j -= 1
                if a == "rstrip":
                    i = 0
                lhs, rhs = f"mojo_{a}({sq(recv)})", sq(recv[i:j])
            elif a == "count" and args[0]:
                lhs, rhs = f"mojo_count({sq(recv)}, {sq(args[0])})", f"{recv.count(args[0])}int"
            elif a == "replace" and len(args) == 2 and args[0]:
                lhs, rhs = f"mojo_replace({sq(recv)}, {sq(args[0])}, {sq(args[1])})", sq(recv.replace(args[0], args[1]))
            elif a == "split" and len(args) == 1 and args[0]:
                lhs = f"mojo_split({sq(recv)}, {sq(args[0])})"
                rhs = "seq![" + ", ".join(sq(p) for p in recv.split(args[0])) + "]"
            elif a == "split" and not args:
                toks, cur = [], None
                for k, b in enumerate(recv):
                    if b in ws:
                        if cur is not None:
                            toks.append(recv[cur:k])
                        cur = None
                    elif cur is None:
                        cur = k
                if cur is not None:
                    toks.append(recv[cur:])
                lhs = f"mojo_split_ws({sq(recv)})"
                rhs = ("seq![" + ", ".join(sq(p) for p in toks) + "]") if toks else "Seq::<Seq<u8>>::empty()"
            elif a in ("lower", "upper") and all(b < 128 for b in recv):
                res = recv.lower() if a == "lower" else recv.upper()
                lhs, rhs = f"mojo_{a}({sq(recv)})", sq(res)
            else:
                return
        except (ValueError, IndexError):
            return
        ctx.pre.append((f"proof {{ assert({lhs} == {rhs}) by (compute_only); }}", e.span))

    def as_bytes_base(self, e: A.Expr, ctx: Ctx) -> Optional[tuple[str, RType]]:
        """`s.as_bytes()` used in place: the String's code and type (its bytes are `s.bytes` / `s@`)."""
        if isinstance(e, A.Call) and isinstance(e.func, A.Attribute) and e.func.attr == "as_bytes" and not e.args:
            code, t = self.expr(e.func.value, ctx)
            if t.kind in ("string", "sstr"):
                return code, t
        return None

    def str_slice(self, base: str, bt: RType, e: A.Subscript, ctx: Ctx) -> tuple[str, RType]:
        """`s[byte=a:b]`: Mojo aborts unless 0 <= a <= b <= len and both ends are codepoint boundaries."""
        sl = e.index[0]
        if e.kw == "codepoint" and isinstance(sl, A.Slice) and not sl.stepped and not ctx.in_spec:
            lo = self.expr(sl.lo, ctx, want=INT)[0] if sl.lo is not None else "0i64"
            hi = self.expr(sl.hi, ctx, want=INT)[0] if sl.hi is not None else f"mstr_count_codepoints(&{base})"
            return f"mstr_cp_slice(&{base}, {lo}, {hi})", STRING  # a copy (the source cannot change meanwhile)
        if e.kw != "byte" or not isinstance(sl, A.Slice):
            raise err(e.span, "String subscripts: only `s[byte=a:b]` is modeled (codepoint/grapheme indexing is not)")
        if ctx.in_spec:
            lo = self.expr(sl.lo, ctx)[0] if sl.lo is not None else "0int"
            hi = self.expr(sl.hi, ctx)[0] if sl.hi is not None else f"{base}.len() as int"
            return f"{base}.subrange({lo}, {hi})", SSTR
        if sl.lo is not None:
            lo, lt_ = self.expr(sl.lo, ctx, want=INT)
            if lt_ != INT:
                raise err(e.span, "slice bounds must be Int")
        else:
            lo = "0i64"
        if sl.hi is not None:
            hi, ht = self.expr(sl.hi, ctx, want=INT)
            if ht != INT:
                raise err(e.span, "slice bounds must be Int")
        else:
            hi = f"{base}.byte_length()"
        return f"mstr_slice(&{base}, {lo}, {hi})", STRING

    def string_ctor(self, e: A.Call, ctx: Ctx) -> tuple[str, RType]:
        """`String()`, `String(s)`, `String(x)` for integers (decimal), `String(b)` for Bool; `String(a, b, ...)` and
        `String(value)` of a Writable struct write each argument into a new String, as Mojo does."""
        kw = dict(e.kwargs)
        if set(kw) - {"sep"} or ("sep" in kw and not isinstance(kw["sep"], A.StrLit)):
            raise err(e.span, "String(...) keyword arguments (a literal `sep=` is modeled)")
        if not ctx.in_spec and e.args and (len(e.args) > 1 or "sep" in kw or (self.peek_type(e.args[0], ctx) or UNIT).kind
                                           in ("struct", "list", "optional", "float", "simd", "tuple")):
            w = ctx.fresh("w")
            ctx.pre.append((f"let mut {w} = MString::empty();", e.span))
            for i, x in enumerate(e.args):
                if i and "sep" in kw:
                    self.write_value(f"&mut {w}", kw["sep"], ctx, e.span)
                self.write_value(f"&mut {w}", x, ctx, e.span)
            return w, STRING
        if e.kwargs:
            raise err(e.span, "String(...) keyword arguments")
        if len(e.args) > 1:
            raise err(e.span, "String(...) with several arguments in a specification")
        if not e.args:
            return ("Seq::<u8>::empty()", SSTR) if ctx.in_spec else ("MString::empty()", STRING)
        a = e.args[0]
        code, t = self.expr(a, ctx)
        if t.kind in ("string", "sstr"):
            return (code, t) if ctx.in_spec else (self.copy_or_temp(a, code), STRING)
        if t.kind == "codepoint" and not ctx.in_spec:
            return f"m2v_cp_string({code})", STRING  # its character
        if t == BOOL:
            tl, fl = self.str_lit("True", ctx)[0], self.str_lit("False", ctx)[0]
            return f"(if {code} {{ {tl} }} else {{ {fl} }})", SSTR if ctx.in_spec else STRING
        if t.is_integral:
            if ctx.in_spec:
                return f"dec_int({code})", SSTR
            if t.int_info.rust == "u128":
                return f"mstr_from_u128({code})", STRING
            return f"mstr_from_i128({code} as i128)", STRING
        if t == ERROR and not ctx.in_spec:
            return f"mojo_error_string(&{code})", STRING  # its message (opaque to proofs)
        raise err(e.span, f"String({t})")

    def variant_method(self, f: A.Attribute, recv: str, vt: RType, e: A.Call, ctx: Ctx) -> tuple[str, RType]:
        sp = e.span
        if f.attr == "unsafe_get" and len(e.params) == 1 and not e.args and not e.kwargs:
            # unchecked in Mojo; here `v[T]`: that T is the active member is an obligation
            return self.expr(A.Subscript(sp, f.value, [e.params[0]]), ctx)
        if f.attr == "isa" and len(e.params) == 1 and not e.args:
            k = self.variant_index(vt, e.params[0], sp)
            if ctx.in_spec:
                return f"(({recv}) is V{k})", BOOL
            return f"(match {recv} {{ {vt.name}::V{k}(_) => true, _ => false }})", BOOL
        if ctx.in_spec:
            raise err(sp, f"Variant.{f.attr} in a spec")
        if f.attr == "set" and len(e.params) == 1 and len(e.args) == 1:
            k = self.variant_index(vt, e.params[0], sp)
            place, _ = self.place(f.value, ctx)
            code, t = self.expr(e.args[0], ctx, want=vt.args[k], consume=True)
            if t != vt.args[k]:
                raise err(sp, f"set[{vt.args[k]}]({t})")
            return f"{{ {place} = {vt.name}::V{k}({code}); }}", UNIT
        if f.attr == "replace" and len(e.params) == 2 and len(e.args) == 1:
            i = self.variant_index(vt, e.params[0], sp)
            k = self.variant_index(vt, e.params[1], sp)
            if not self.is_copy_type(vt.args[k]):
                raise err(sp, "Variant.replace taking out a non-trivial value")
            place, _ = self.place(f.value, ctx)
            code, t = self.expr(e.args[0], ctx, want=vt.args[i], consume=True)
            if t != vt.args[i]:
                raise err(sp, f"replace[{vt.args[i]}, ...]({t})")
            # Mojo aborts unless the taken-out type is active; Verus must prove it is.
            return f"{place}.replace_{i}_{k}({code})", vt.args[k]
        raise err(sp, f"Variant.{f.attr}")

    def variant_get(self, base: str, vt: RType, idx: A.Expr, ctx: Ctx, sp: Span) -> tuple[str, RType]:
        """`v[T]`: Mojo aborts unless `T` is the active member."""
        k = self.variant_index(vt, idx, sp)
        m = vt.args[k]
        if ctx.in_spec:
            code = f"({base})->V{k}_0"
            if m.is_int:
                return f"({code} as int)", SPECINT
            if m.kind in ("list", "array"):
                return f"{code}@", seq_of(m.args[0])
            return code, m
        if self.is_copy_type(m):
            return f"{base}.get_{k}()", m
        return f"(*{base}.get_{k}())", m

    # ------------------------------------------------------------- Dict / Set

    def dict_method(self, f: A.Attribute, t: RType, e: A.Call, ctx: Ctx) -> tuple[str, RType]:
        if ctx.in_spec:
            raise err(e.span, f"{t} methods in a spec (use `k in d`, `d[k]`, `len(d)`)")
        kt = t.args[0]
        if t.kind == "set" and f.attr in self.SET_HELPERS and len(e.args) == 1 and not e.kwargs \
                and (kt.is_int and kt.int_info.bits <= 64 or kt in (BOOL, STRING)):
            # the stdlib bodies (std/collections/set.mojo), as translator helpers: exact iteration order
            sig = self.set_helper(f.attr, kt)
            return self.user_call(sig, [f.value, e.args[0]], [], ctx, e.span)
        if f.attr == "copy" and not e.args and not e.kwargs and kt == STRING \
                and (t.kind == "set" or t.args[1].is_int or t.args[1] == BOOL):
            # a String-keyed Dict/Set: copied entry by entry in iteration order (a translator helper)
            vt = t.args[1] if t.kind == "dict" else None
            ty = f"Set[String]" if vt is None else f"Dict[String, {vt}]"
            body = (["var r = Set[String]()", "for v in a:", "    r.add(v)"] if vt is None else
                    [f"var r = {ty}()", "for it in a.items():", "    r[it.key] = it.value"]) + ["return r^"]
            name = "m2v_copy_" + re.sub(r"\W", "_", t.rust())
            sig = self.mojo_helper(name, f"def {name}(a: {ty}) -> {ty}:\n" + "".join(f"    {ln}\n" for ln in body))
            return self.user_call(sig, [f.value], [], ctx, e.span)
        if f.attr == "copy" and not e.args and not e.kwargs and (kt.is_int or kt == BOOL) \
                and (t.kind == "set" or self.is_copy_type(t.args[1])):
            # `.copy()`: a new Dict/Set with the same entries in the same order (verified, collections_rs)
            code, _ = self.expr(f.value, ctx)
            return f"{code}.copy()", t
        if t.kind == "set" and f.attr == "add" and len(e.args) == 1:
            place, _ = self.place(f.value, ctx)
            k, at = self.expr(e.args[0], ctx, want=kt, consume=kt == STRING)
            if at != kt:
                raise err(e.span, f"add({at}) to {t}")
            return f"{{ let _ = {place}.insert({k}); }}", UNIT
        if (t.kind == "dict" and f.attr == "pop" or t.kind == "set" and f.attr == "remove") and len(e.args) == 1:
            place, _ = self.place(f.value, ctx)
            k, at = self.expr(e.args[0], ctx, want=kt, consume=kt == STRING)
            if at != kt:
                raise err(e.span, f"{f.attr}({at}) on {t}")
            if t.kind == "dict" and not self.is_copy_type(t.args[1]):
                raise err(e.span, "Dict.pop of non-trivial values")
            tmp = ctx.fresh("key")
            ctx.pre.append((f"let {tmp}: {kt.rust()} = {k};", e.span))
            self.missing_key(f"{place}.{'contains_key' if t.kind == 'dict' else 'contains'}(&{tmp})", kt, ctx, e.span)
            if t.kind == "dict":
                return f"{place}.pop(&{tmp})", t.args[1]
            return f"{place}.remove(&{tmp})", UNIT
        if t.kind == "dict" and f.attr == "pop" and len(e.args) == 2 and not e.kwargs:
            # `d.pop(k, default)`: no error when the key is missing
            vt = t.args[1]
            if not self.is_copy_type(vt):
                raise err(e.span, "Dict.pop of non-trivial values")
            place, _ = self.place(f.value, ctx)
            k, at = self.expr(e.args[0], ctx, want=kt, consume=kt == STRING)
            dflt, dt = self.expr(e.args[1], ctx, want=vt)
            if at != kt or dt != vt:
                raise err(e.span, f"pop({at}, {dt}) on {t}")
            tmp, dv = ctx.fresh("key"), ctx.fresh("dflt")
            ctx.pre.append((f"let {tmp}: {kt.rust()} = {k};", e.span))
            ctx.pre.append((f"let {dv}: {vt.rust()} = {dflt};", e.span))
            return f"(if {place}.contains_key(&{tmp}) {{ {place}.pop(&{tmp}) }} else {{ {dv} }})", vt
        if t.kind == "dict" and f.attr == "get" and 1 <= len(e.args) + len(e.kwargs) <= 2 \
                and set(dict(e.kwargs)) <= {"default"}:
            # `d.get(k)`: an Optional copy of the value; `d.get(k, default)`: the value, or the default
            vt = t.args[1]
            if not (self.is_copy_type(vt) or vt == STRING):
                raise err(e.span, f"Dict.get of {vt} values")
            place, _ = self.place(f.value, ctx)
            k, at = self.expr(e.args[0], ctx, want=kt, consume=kt == STRING)
            if at != kt:
                raise err(e.span, f"get({at}) on {t}")
            tmp = ctx.fresh("key")
            ctx.pre.append((f"let {tmp}: {kt.rust()} = {k};", e.span))
            val = "v.m2v_copy()" if vt == STRING else "*v"
            dflt_e = e.args[1] if len(e.args) == 2 else dict(e.kwargs).get("default")
            if dflt_e is None:
                return f"(match {place}.get(&{tmp}) {{ Some(v) => Some({val}), None => None }})", optional_of(vt)
            dflt, dt = self.expr(dflt_e, ctx, want=vt, consume=True)
            if dt != vt and not (vt == STRING and dt.kind == "string"):
                raise err(e.span, f"get({at}, {dt}) on {t}")
            dv = ctx.fresh("dflt")
            ctx.pre.append((f"let {dv}: {vt.rust()} = {dflt};", e.span))
            return f"(match {place}.get(&{tmp}) {{ Some(v) => {val}, None => {dv} }})", vt
        if t.kind == "set" and f.attr == "insert" and len(e.args) == 1 and not e.kwargs:
            # `s.insert(x)` returns the displaced equal element (None when x is new)
            place, _ = self.place(f.value, ctx)
            k, at = self.expr(e.args[0], ctx, want=kt, consume=True)
            if at != kt:
                raise err(e.span, f"insert({at}) into {t}")
            tmp, had = ctx.fresh("key"), ctx.fresh("had")
            ctx.pre.append((f"let {tmp}: {kt.rust()} = {k};", e.span))
            ctx.pre.append((f"let {had}: bool = {place}.contains(&{tmp});", e.span))
            back = f"{tmp}.m2v_copy()" if kt == STRING else tmp
            return f"{{ let m2v_back = {back}; {place}.insert({tmp}); if {had} {{ Some(m2v_back) }} else {{ None }} }}", \
                optional_of(kt)
        if t.kind == "set" and f.attr == "discard" and len(e.args) == 1 and not e.kwargs:
            place, _ = self.place(f.value, ctx)
            k, at = self.expr(e.args[0], ctx, want=kt, consume=kt == STRING)
            if at != kt:
                raise err(e.span, f"discard({at}) on {t}")
            tmp = ctx.fresh("key")
            ctx.pre.append((f"let {tmp}: {kt.rust()} = {k};", e.span))
            return f"{{ if {place}.contains(&{tmp}) {{ {place}.remove(&{tmp}); }} }}", UNIT
        if f.attr == "clear" and not e.args and not e.kwargs:
            place, _ = self.place(f.value, ctx)
            path = t.rust().replace("<", "::<", 1)  # expression position needs the turbofish
            return f"{{ {place} = {path}::new(); }}", UNIT  # a fresh, empty collection
        if t.kind == "dict" and f.attr == "get" and len(e.args) == 1:
            vt = t.args[1]
            if not self.is_copy_type(vt):
                raise err(e.span, "Dict.get of non-trivial values")
            recv, _ = self.expr(f.value, ctx)
            k, at = self.expr(e.args[0], ctx, want=kt, consume=kt == STRING)
            tmp, v = ctx.fresh("key"), ctx.fresh("v")
            return (f"{{ let {tmp}: {kt.rust()} = {k}; match {recv}.get(&{tmp}) "
                    f"{{ Some({v}) => Some(*{v}), None => None }} }}"), optional_of(vt)
        raise err(e.span, f"{t}.{f.attr}")

    @staticmethod
    def key_error_text(kt: RType) -> str:
        """What Mojo prints for a missing key (docs/semantics-facts.md)."""
        if kt == BOOL:
            return "DictKeyError[Bool]()"
        if kt == STRING:
            return "DictKeyError[String]()"
        return f"DictKeyError[SIMD[DType.{kt.name.lower()}, 1]]()"

    def missing_key(self, present: str, kt: RType, ctx: Ctx, sp: Span) -> None:
        """Hoisted `if !present { raise DictKeyError }` (Dict.pop, Set.remove)."""
        if ctx.no_hoist:
            raise err(sp, "an operation that can raise inside a condition; bind it to a variable first")
        ev = ctx.fresh("e")
        prop = self.propagate(ev, ERROR, ctx, sp)
        ctx.pre.append((f"if !{present} {{", sp))
        ctx.pre.append((f"    let {ev} = MojoError::new({rust_str(self.key_error_text(kt))});", None))
        for ln in prop:
            ctx.pre.append(("    " + ln, None))
        ctx.pre.append(("}", None))

    def optional_index(self, e: A.Subscript, ot: RType, ctx: Ctx) -> tuple[str, RType]:
        """`opt[]` raises `EmptyOptionalError[T]()` in Mojo when the Optional is empty (observed)."""
        sp, vt = e.span, ot.args[0]
        if not (vt.is_int or vt == BOOL or vt == STRING):
            raise err(sp, f"`opt[]` of {ot} (integer, Bool and String payloads are modeled)")
        if ctx.no_hoist:
            raise err(sp, "`opt[]` (which can raise) inside a condition; bind it to a variable first")
        base, _ = self.expr(e.value, ctx)
        out, ev = ctx.fresh("ov"), ctx.fresh("e")
        prop = self.propagate(ev, ERROR, ctx, sp)
        text = self.key_error_text(vt).replace("DictKeyError", "EmptyOptionalError")
        ctx.pre.append((f"let {out}: {vt.rust()} = match &{base} {{", sp))
        ctx.pre.append((f"    Some(v) => {'v.m2v_copy()' if vt == STRING else '*v'},", None))
        ctx.pre.append(("    None => {", None))
        ctx.pre.append((f"        let {ev} = MojoError::new({rust_str(text)});", None))
        for ln in prop:
            ctx.pre.append(("        " + ln, None))
        ctx.pre.append(("    }", None))
        ctx.pre.append(("};", None))
        return out, vt

    def dict_index(self, base: str, t: RType, idx: A.Expr, ctx: Ctx, sp: Span) -> tuple[str, RType]:
        """`d[k]` raises `DictKeyError` in Mojo when the key is missing."""
        kt, vt = t.args
        if not self.is_copy_type(vt):
            raise err(sp, "reading non-trivial Dict values")
        k, at = self.expr(idx, ctx, want=kt, consume=kt == STRING)
        if at != kt:
            raise err(sp, f"key {at} for {t}")
        if ctx.no_hoist:
            raise err(sp, "`d[k]` (which can raise) inside a condition; bind it to a variable first")
        tmp, out, ev = ctx.fresh("key"), ctx.fresh("dv"), ctx.fresh("e")
        prop = self.propagate(ev, ERROR, ctx, sp)
        ctx.pre.append((f"let {tmp}: {kt.rust()} = {k};", sp))
        ctx.pre.append((f"let {out}: {vt.rust()} = match {base}.get(&{tmp}) {{", sp))
        ctx.pre.append((f"    Some(v) => *v,", None))
        ctx.pre.append(("    None => {", None))
        ctx.pre.append((f"        let {ev} = MojoError::new({rust_str(self.key_error_text(kt))});", None))
        for ln in prop:
            ctx.pre.append(("        " + ln, None))
        ctx.pre.append(("    }", None))
        ctx.pre.append(("};", None))
        return out, vt

    # ------------------------------------------------------------- tuples

    def tuple_lit(self, e: A.TupleLit, ctx: Ctx, want: Optional[RType], consume: bool) -> tuple[str, RType]:
        if not e.elts:
            if want is not None and want.kind == "tuple" and not want.args and not ctx.in_spec:
                return "()", want  # an empty variadic pack
            raise err(e.span, "empty tuple")
        wants = list(want.args) if want is not None and want.kind == "tuple" and len(want.args) == len(e.elts) \
            else [None] * len(e.elts)
        codes, ts = [], []
        for x, w in zip(e.elts, wants):
            c, t = self.expr(x, ctx, want=w, consume=True)
            codes.append(c)
            ts.append(t)
        inner = ", ".join(codes)
        return (f"({inner},)" if len(codes) == 1 else f"({inner})"), tuple_of(ts)

    # ------------------------------------------------------------- lists and arrays

    def index_expr(self, e: A.Expr, ctx: Ctx) -> str:
        code, t = self.expr(e, ctx, want=INT)
        if ctx.in_spec:
            return code
        if not t.is_int:
            raise err(e.span, f"index must be an integer, got {t}")
        # Mojo aborts on negative or too-large indices; Verus must prove 0 <= i < len (P4/P5). Any integer
        # type indexes (Mojo accepts e.g. `xs[UInt(i)]`); the value is converted to usize only when in range.
        tmp = ctx.fresh("i")
        info = t.int_info
        checks = ([f"0 <= {tmp}"] if info.signed else []) + ([f"{tmp} <= 0xffff_ffff_ffff_ffff"] if info.bits > 64 else [])
        proof = f"proof {{ assert({' && '.join(checks)}); }} " if checks else ""
        return f"{{ let {tmp}: {info.rust} = {code}; {proof}{tmp} as usize }}"

    def user_subscript(self, e: A.Subscript, ctx: Ctx, method: str) -> bool:
        """`x[i, j]` on a user struct with `__getitem__` / `__setitem__` (no slices or keyword indices)."""
        if e.kw is not None or not e.index or any(isinstance(i, (A.Slice, A.KwArg)) for i in e.index):
            return False
        pt = self.peek_type(e.value, ctx)
        return pt is not None and pt.kind == "struct" and pt.name in self.structs \
            and method in self.structs[pt.name].methods

    def subscript(self, e: A.Subscript, ctx: Ctx) -> tuple[str, RType]:
        if ctx.in_spec and self.raw_used and self.is_raw_deref(e, ctx):
            return self.raw_spec_value(e, ctx)
        if self.cells_fields and len(e.index) == 1 and e.kw is None:
            p_ = lifetimes._span_of_field(e.value, self.cells_fields)
            if p_ is not None:
                return self.cells_op("get", A.Call(e.span, A.Name(e.span, "m2v_cells_get"), [p_, e.index[0]]), ctx)
        if self.keyed_types and ctx.in_spec and len(e.index) == 1 and e.kw is None:
            dt_ = self.peek_type(e.value, ctx)
            if dt_ is not None and dt_.kind == "kdict" and self.keyed_verified(dt_):
                dc_, _ = self.expr(e.value, ctx)
                kc_, kt_ = self.expr(e.index[0], ctx)
                vt_ = dt_.args[1]
                code_ = f"{dc_}.lookup({kc_})"
                return (f"({code_} as int)", SPECINT) if vt_.is_int else (code_, vt_)
        if self.keyed_types and not ctx.in_spec and len(e.index) == 1 and e.kw is None:
            dt_ = self.peek_type(e.value, ctx)
            if dt_ is not None and dt_.kind == "kdict":
                dc_, _ = self.expr(e.value, ctx)
                if not self.keyed_verified(dt_):
                    return f"{dc_}.get({self.keyed_arg(e.index[0], dt_, ctx)})", dt_.args[1]  # (missing: stops the run)
                # `d[k]` raises DictKeyError[K]() when the key is missing (observed)
                if ctx.no_hoist:
                    raise err(e.span, "`d[k]` (which can raise) inside a condition; bind it to a variable first")
                out, ev = ctx.fresh("dv"), ctx.fresh("e")
                ka_ = self.keyed_arg(e.index[0], dt_, ctx)
                prop = self.propagate(ev, ERROR, ctx, e.span)
                vt_ = dt_.args[1]
                ctx.pre.append((f"let {out}: {vt_.rust()} = match {dc_}.get_opt({ka_}) {{", e.span))
                ctx.pre.append(("    Some(v) => v,", None))
                ctx.pre.append(("    None => {", None))
                kname = self.structs[dt_.args[0].name].decl.name
                ctx.pre.append((f"        let {ev} = MojoError::new({rust_str(f'DictKeyError[{kname}]()')});", None))
                for ln in prop:
                    ctx.pre.append(("        " + ln, None))
                ctx.pre.append(("    }", None))
                ctx.pre.append(("};", None))
                return out, vt_
        if isinstance(e.value, A.Name) and e.value.id in self.trivial_preds and ctx.lookup(e.value.id) is None:
            return ("true" if self.const_eval(e) else "false"), BOOL  # `IsTriviallyCopyable[T]`
        if isinstance(e.value, A.Name) and e.value.id in self.param_aliases and e.kw is None \
                and ctx.lookup(e.value.id) is None:
            return self.expr(self.expand_param_alias(e.value.id, list(e.index), e.span), ctx)  # `AddOne[2]`
        if not e.index and isinstance(e.value, A.Name):
            pv = ctx.lookup(e.value.id)
            if pv is not None and pv.conv == "ptralias":
                return self.expr(getattr(pv, "place"), ctx)  # `p[]`: the place p points to
        if not e.index and e.kw is None and self.arc_imported:
            pt0 = self.peek_type(e.value, ctx)
            if pt0 is not None and pt0.kind == "arc":
                return self.arc_get(e.value, pt0, ctx)
        if not e.index and e.kw is None and self.owned_deref(e.value, ctx):
            return self.expr(e.value, ctx)  # `p[]` of an OwnedPointer: the value it owns
        if self.ref_fns and not ctx.in_spec:
            pl = self.ref_call_of(e, ctx)
            if pl is not None:
                return self.expr(pl, ctx)
        if self.user_subscript(e, ctx, "__getitem__"):
            return self.expr(A.Call(e.span, A.Attribute(e.span, e.value, "__getitem__"), list(e.index)), ctx)
        if len(e.index) != 1:
            pt0 = self.peek_type(e.value, ctx) if not e.index else None
            if pt0 is not None and pt0.kind == "ptr":
                return self.ptr_read(e, ctx)
            if pt0 is not None and pt0.kind == "raw":
                return self.raw_read(e, ctx)
            if pt0 is not None and pt0.kind == "optional" and not ctx.in_spec:
                return self.optional_index(e, pt0, ctx)
            raise err(e.span, "multi-dimensional subscript")
        ab = self.as_bytes_base(e.value, ctx) if e.kw is None else None
        if ab is not None:
            # `s.as_bytes()[i]`: a Byte; Mojo aborts out of range (negative literal indices do not compile)
            if ctx.in_spec:
                idx, _ = self.expr(e.index[0], ctx)
                return f"({ab[0]}[{idx}] as int)", SPECINT
            return f"{ab[0]}.bytes[{self.index_expr(e.index[0], ctx)}]", BYTE
        pt0 = self.peek_type(e.value, ctx)
        if pt0 is not None and pt0.kind == "ptr":
            return self.ptr_read(e, ctx)
        if pt0 is not None and pt0.kind == "raw" and e.kw in ("unsafe_offset", None):
            return self.raw_read(e, ctx)
        if not ctx.in_spec and self.is_span_expr(e.value, ctx) and e.kw is None:
            if isinstance(e.index[0], A.Slice) or self.is_span_expr(e, ctx):
                raise err(e.span, "a slice is a Span: bind it to a variable or pass it to a Span argument")
            r = self.span_of(e.value, ctx)
            assert r is not None
            return self.span_get(r, e.index[0], ctx, e.span)
        if not ctx.in_spec and self.is_span_expr(e, ctx):
            raise err(e.span, "a slice is a Span: bind it to a variable or pass it to a Span argument")
        base, bt = self.expr(e.value, ctx)
        if any(isinstance(x, A.Slice) and x.stepped for x in e.index) and bt.kind not in ("list", "seq"):
            raise err(e.span, f"strided slices of {bt} (Lists are modeled)")
        if bt.kind in ("string", "sstr"):
            return self.str_slice(base, bt, e, ctx)
        if ctx.in_spec and bt.kind == "seq" and e.kw is None and len(e.index) == 1 and isinstance(e.index[0], A.Slice) \
                and e.index[0].stepped:
            # `xs[a:b:c]` in a spec: the elements mojo_vec_strided selects (Slice.indices normalization)
            sl = e.index[0]
            n = f"({base}.len() as int)"
            given = lambda x: ("false", "0int") if x is None else ("true", self.spec_coerce(x, ctx, SPECINT))
            (hs, s0), (he, e0) = given(sl.lo), given(sl.hi)
            st = self.spec_coerce(sl.step, ctx, SPECINT) if sl.step is not None else "1int"
            return (f"strided({base}, slice_start({hs}, {s0}, {n}, {st}), slice_end({he}, {e0}, {n}, {st}), {st})",
                    bt)
        if ctx.in_spec and bt.kind == "seq" and e.kw is None and len(e.index) == 1 and isinstance(e.index[0], A.Slice):
            # `xs[a:b]` in a spec: the subsequence (Verus's subrange; bounds are not clamped)
            sl = e.index[0]
            lo = self.spec_coerce(sl.lo, ctx, SPECINT) if sl.lo is not None else "0int"
            hi = self.spec_coerce(sl.hi, ctx, SPECINT) if sl.hi is not None else f"({base}.len() as int)"
            return f"{base}.subrange({lo}, {hi})", bt
        if e.kw is None and len(e.index) == 1 and isinstance(e.index[0], A.Slice) and e.index[0].stepped \
                and bt.kind == "list" and not ctx.in_spec:
            return self.strided_slice(base, bt, e.index[0], ctx, e.span)
        if e.kw is not None or isinstance(e.index[0], A.Slice):
            raise err(e.span, f"keyword subscript or slice on {bt}")
        if bt.kind == "tuple":
            idx = e.index[0]
            if not isinstance(idx, A.IntLit):
                try:
                    v = self.const_eval(idx)  # a compile-time index (`args[i]` in `comptime for i in ...`)
                    if isinstance(v, int) and not isinstance(v, bool):
                        idx = A.IntLit(idx.span, v)
                except TranslateError:
                    pass
            if not isinstance(idx, A.IntLit) or not 0 <= idx.value < len(bt.args):
                raise err(e.span, f"tuple index must be a literal in 0..{len(bt.args) - 1}")
            et = bt.args[idx.value]
            code = f"{base}.{idx.value}"
            if ctx.in_spec and et.is_int:
                return f"({code} as int)", SPECINT
            if ctx.in_spec and et.kind in ("list", "array"):
                return f"{code}@", seq_of(et.args[0])  # a collection element: its view, as for a variable
            if ctx.in_spec and et.kind == "string":
                return f"{code}@", SSTR
            return code, et
        if bt.kind == "dict" and not ctx.in_spec:
            return self.dict_index(base, bt, e.index[0], ctx, e.span)
        if bt.kind == "variant":
            return self.variant_get(base, bt, e.index[0], ctx, e.span)
        if ctx.in_spec and bt.kind == "tmap":
            kt = bt.args[0]
            k = self.spec_coerce(e.index[0], ctx, kt) if kt.is_integral else self.expr(e.index[0], ctx, want=kt)[0]
            return f"{base}[{k}]", bt.args[1]  # the token stored at k
        if ctx.in_spec and bt.kind == "map":
            k, _ = self.expr(e.index[0], ctx)
            if bt.args[0].is_int:
                k = f"({k}) as {bt.args[0].rust()}"
            vt = bt.args[1]
            if vt.kind in ("list", "array"):
                return f"{base}[{k}]@", seq_of(vt.args[0])
            if vt.kind == "string":
                return f"{base}[{k}]@", SSTR
            return (f"{base}[{k}]" if not vt.is_int else f"({base}[{k}] as int)"), (SPECINT if vt.is_int else vt)
        if ctx.in_spec:
            if bt.kind not in ("seq", "simd"):
                raise err(e.span, f"subscript on {bt}")
            idx, it = self.expr(e.index[0], ctx)
            et = bt.args[0]
            code = f"{base}[{idx}]"
            if et.is_int:
                return f"({code} as int)", SPECINT
            if et.kind == "string":
                return f"{code}@", SSTR
            if et.kind in ("list", "array"):
                return f"{code}@", seq_of(et.args[0])
            return code, et
        if (bt.is_int or bt == BOOL or bt.kind == "float") and len(e.index) == 1 and e.kw is None \
                and not isinstance(e.index[0], A.Slice):
            # `x[i]` of a scalar (a one-lane SIMD): lane 0 is the value; another index is an obligation
            ic, _ = self.expr(e.index[0], ctx, want=INT)
            return f"{{ proof {{ assert(({ic}) as int == 0); }} {base} }}", bt
        if bt.kind not in ("list", "array", "simd"):
            raise err(e.span, f"subscript on {bt}")
        et = bt.args[0]
        idx = self.index_expr(e.index[0], ctx)
        # Non-trivial elements are used in place (field reads, method calls, `&` arguments);
        # moving one out is rejected where values are consumed.
        return f"{base}[{idx}]", et

    def dict_comp(self, e: A.DictComp, ctx: Ctx) -> tuple[str, RType]:
        """`{k: f(k) for k in s}` in a spec: the Map with domain `s` (a Set or a List's elements)."""
        c = e.comp
        if not ctx.in_spec:
            raise err(e.span, "dict comprehensions are only modeled in specs (build the Dict with a loop)")
        if not (isinstance(e.key, A.Name) and e.key.id == c.var):
            raise err(e.span, "a spec dict comprehension's key must be its loop variable")
        it, itt = self.expr(c.iter, ctx)
        if itt.kind not in ("sset", "seq"):
            raise err(e.span, f"dict comprehension over {itt} (a Set or List)")
        et = itt.args[0]
        bt = SPECINT if et.is_int else et
        v = rname(c.var)
        ctx.scopes.append({c.var: Var(v, et, "bound")})
        try:
            # the domain is the (finite) source set, filtered by the condition
            dom = it if itt.kind == "sset" else f"{it}.to_set()"
            if c.cond is not None:
                dom = f"{dom}.filter(|{v}: {et.rust()}| {self.cond(c.cond, ctx)})"
            val, vt = self.expr(c.elt, ctx)
        finally:
            ctx.scopes.pop()
        return f"Map::<{et.rust()}, {vt.rust()}>::new({dom}, |{v}: {et.rust()}| {val})", \
            RType("map", "", (et, vt))

    def dict_lit(self, e: A.DictLit, ctx: Ctx, want: Optional[RType]) -> tuple[str, RType]:
        """`{k: v, ...}`: inserts in source order (a repeated key keeps its first position and its last value,
        as observed); in specs, a Map."""
        if not e.pairs:
            raise err(e.span, "empty dict literal (use Dict[K, V]())")
        if ctx.in_spec:
            kt = want.args[0] if want is not None and want.kind in ("map", "dict") else None
            vt = want.args[1] if want is not None and want.kind in ("map", "dict") else None
            codes = []
            for k, v in e.pairs:
                kc, kty = self.expr(k, ctx, want=kt)
                vc, vty = self.expr(v, ctx, want=vt)
                kt, vt = kt or kty, vt or vty
                codes.append((kc, vc))
            assert kt is not None and vt is not None
            mk = SPECINT if kt.is_integral else kt
            mv = SPECINT if vt.is_integral else vt
            return f"Map::<{mk.rust()}, {mv.rust()}>::empty()" + "".join(f".insert({k}, {v})" for k, v in codes), \
                RType("map", "", (mk, mv))
        if want is not None and want.kind == "dict":
            dt = want
        else:
            k0, v0 = e.pairs[0]
            kt0 = self.peek_type(k0, ctx) if not isinstance(k0, A.IntLit) else INT
            vt0 = self.peek_type(v0, ctx) if not isinstance(v0, A.IntLit) else INT
            if kt0 is None or vt0 is None:
                raise err(e.span, "cannot infer the dict literal's type (annotate the variable)")
            if kt0.kind == "sstr":
                kt0 = STRING
            dt = RType("dict", "", (kt0, vt0))
            if not (kt0.is_int or kt0 == BOOL or kt0 == STRING):
                raise err(e.span, f"Dict keys must be integers, Bool or String, got {kt0}")
            keys = self.dict_keys
            if kt0 != STRING and kt0.rust() not in keys:
                keys.append(kt0.rust())
        kt, vt = dt.args
        tmp = ctx.fresh("d")
        parts = [f"let mut {tmp} = {dt.rust().replace('<', '::<', 1)}::new();"]
        for k, v in e.pairs:
            kc, kty = self.expr(k, ctx, want=kt, consume=True)
            vc, vty = self.expr(v, ctx, want=vt, consume=True)
            if kty != kt or vty != vt:
                raise err(e.span, f"dict literal entry {kty}: {vty}, expected {kt}: {vt}")
            parts.append(f"{tmp}.insert({kc}, {vc});")
        return "{ " + " ".join(parts) + f" {tmp} }}", dt

    def spec_seq_lit(self, e: A.ListLit, ctx: Ctx, want: Optional[RType]) -> tuple[str, RType]:
        """`[a, b]` in a spec: a Seq (compared with List/Array views), elements at the expected type."""
        et = want.args[0] if want is not None and want.kind in ("seq", "list", "array") and want.args else None
        if et is None and e.elts:
            et = self.expr(e.elts[0], ctx)[1]
        if et is None:
            raise err(e.span, "empty list literal in a spec needs a type context")
        codes = [self.spec_coerce(x, ctx, et) if et.is_integral else self.expr(x, ctx, want=et)[0] for x in e.elts]
        if not codes:
            return f"Seq::<{et.rust()}>::empty()", seq_of(et)
        return "seq![" + ", ".join(codes) + "]", seq_of(et)

    def list_lit(self, e: A.ListLit, ctx: Ctx, want: RType) -> tuple[str, RType]:
        et = want.args[0]
        tmp = ctx.fresh("l")
        parts = [f"let mut {tmp}: {want.rust()} = Vec::new();"]
        facts = []
        for k, x in enumerate(e.elts):
            code, t = self.expr(x, ctx, want=et, consume=True)
            if t != et:
                raise err(x.span, f"list element {t}, expected {et}")
            parts.append(f"{tmp}.push({code});")
            if isinstance(x, (A.IntLit, A.BoolLit)) and k < 32:
                facts.append(f"assert({tmp}@[{k}] == {code});")
        if facts:
            # each literal element's position, as Verus knows for an array literal (witnesses for `x in xs`)
            parts.append("proof { " + " ".join(facts) + " }")
        return "{ " + " ".join(parts) + f" {tmp} }}", want

    def array_lit(self, e: A.ListLit, ctx: Ctx, want: Optional[RType]) -> tuple[str, RType]:
        """An unannotated `[a, b, c]` is an `Array[T, N]` in Mojo 1.0+."""
        if not e.elts:
            raise err(e.span, "empty array literal needs a type")
        et = want.args[0] if want is not None and want.kind == "array" else None
        if want is not None and want.kind == "array" and int(want.name) != len(e.elts):
            raise err(e.span, f"array literal has {len(e.elts)} elements, expected {want.name}")
        codes = []
        for x in e.elts:
            if et is not None and et.kind == "float" and isinstance(x, A.IntLit):
                c, t = self.float_lit(A.FloatLit(x.span, str(x.value)), et, ctx)  # `[2, 4]` of Float64 elements
            else:
                c, t = self.expr(x, ctx, want=et, consume=True)
            if et is None:
                et = t
            elif t != et:
                raise err(x.span, f"array element {t}, expected {et}")
            codes.append(c)
        assert et is not None
        return f"[{', '.join(codes)}]", array_of(et, len(codes))

    def list_method(self, f: A.Attribute, lt: RType, e: A.Call, ctx: Ctx) -> tuple[str, RType]:
        if ctx.in_spec:
            raise err(e.span, "list methods in a spec")
        et = lt.args[0]
        if f.attr == "append":
            place, pt = self.place(f.value, ctx)
            if len(e.args) != 1:
                raise err(e.span, "append() takes one argument")
            code, t = self.expr(e.args[0], ctx, want=et, consume=True)
            if t != et:
                raise err(e.span, f"append({t}) to {lt}")
            return f"{place}.push({code})", UNIT
        if f.attr == "pop" and not e.args:
            place, pt = self.place(f.value, ctx)
            return f"{place}.pop().unwrap()", et
        if f.attr == "copy" and not e.args:
            if not self.is_copy_type(et):
                raise err(e.span, "copying a list of non-trivial elements (phase 3)")
            recv, _ = self.expr(f.value, ctx)
            return f"mojo_vec_copy(&{recv})", lt
        if f.attr == "clear" and not e.args and not e.kwargs:
            place, _ = self.place(f.value, ctx)
            return f"{place}.clear()", UNIT
        if f.attr in ("insert", "pop") and len(e.args) == (2 if f.attr == "insert" else 1) and not e.kwargs:
            # Python-style negative indices are not modeled: the index must be proved to be in range
            # (insert: 0 <= i <= len, pop: 0 <= i < len; Mojo aborts outside its accepted range)
            ic, it = self.expr(e.args[0], ctx, want=INT)
            if it != INT:
                raise err(e.args[0].span, f"{f.attr}() index must be Int")
            tmp = ctx.fresh("i")
            ctx.pre.append((f"let {tmp}: i64 = {ic};", e.span))
            ctx.pre.append((f"proof {{ assert(0 <= {tmp}); }}", e.span))
            if f.attr == "insert":
                code, t = self.expr(e.args[1], ctx, want=et, consume=True)
                if t != et:
                    raise err(e.span, f"insert({t}) into {lt}")
                place, _ = self.place(f.value, ctx)
                return f"{place}.insert({tmp} as usize, {code})", UNIT
            place, _ = self.place(f.value, ctx)
            return f"{place}.remove({tmp} as usize)", et
        if f.attr == "extend" and len(e.args) == 1 and not e.kwargs:
            code, t = self.expr(e.args[0], ctx, consume=True)
            if t != lt:
                raise err(e.span, f"extend({t}) of {lt}")
            if not (isinstance(e.args[0], A.Transfer) or self._is_temp(e.args[0])):
                raise err(e.span, "extend() takes its argument by value: pass `other^` or `other.copy()`")
            tmp = ctx.fresh("ext")
            ctx.pre.append((f"let mut {tmp}: {lt.rust()} = {code};", e.span))
            place, _ = self.place(f.value, ctx)
            return f"{place}.append(&mut {tmp})", UNIT
        if f.attr in ("index", "try_index") and (et.is_int and et.int_info.bits <= 64 or et in (BOOL, STRING)):
            return self.list_index(f, lt, e, ctx)
        raise err(e.span, f"List.{f.attr} is not modeled")

    def mojo_helper(self, name: str, text: str) -> FnSig:
        """A helper the translator writes in Mojo (the stdlib body's semantics), translated like program code (so it
        is verified like it) and emitted once per emitter."""
        if name in self._helpers:
            return self._helpers[name]
        fd = build_module(text, f"<m2v {name}>").decls[0]
        saved = self.tenv
        self.tenv = {}
        try:
            sig = self.signature(fd)  # type: ignore[arg-type]
        finally:
            self.tenv = saved
        sig.rust = rname(name)
        sig.owner = None
        self.pending_fns.append(sig)
        self._helpers[name] = sig
        return sig

    SET_BINOPS = {"|": "union", "&": "intersection", "-": "difference", "^": "symmetric_difference"}
    SET_INPLACE = {"|": "update", "&": "intersection_update", "-": "difference_update",
                   "^": "symmetric_difference_update"}
    SET_CMP = {"<=": "issubset", ">=": "issuperset", "<": "m2v_lt", ">": "m2v_gt"}
    # Set methods as the stdlib writes them (std/collections/set.mojo); `{S}` is the set type, `{T}` the element
    SET_BODIES = {
        "union": ("(a: {S}, b: {S}) -> {S}", ["var result = {S}()", "for v in a:", "    result.add(v)",
                                               "for o in b:", "    result.add(o)", "return result^"]),
        "intersection": ("(a: {S}, b: {S}) -> {S}", ["var result = {S}()", "for v in a:", "    if v in b:",
                                                      "        result.add(v)", "return result^"]),
        "difference": ("(a: {S}, b: {S}) -> {S}", ["var result = {S}()", "for v in a:", "    if v not in b:",
                                                    "        result.add(v)", "return result^"]),
        "symmetric_difference": ("(a: {S}, b: {S}) -> {S}", [
            "var result = {S}()", "for v in a:", "    if v not in b:", "        result.add(v)",
            "for v in b:", "    if v not in a:", "        result.add(v)", "return result^"]),
        "update": ("(mut a: {S}, b: {S})", ["for v in b:", "    a.add(v)"]),
        "intersection_update": ("(mut a: {S}, b: {S})", [
            "if len(a) > len(b):", "    var keep = {S}()", "    for v in b:", "        if v in a:",
            "            keep.add(v)", "    a = keep^", "else:", "    var to_remove = List[{T}]()",
            "    for v in a:", "        if v not in b:", "            to_remove.append(v)",
            "    for v in to_remove:", "        try:", "            a.remove(v)", "        except:", "            pass"]),
        "difference_update": ("(mut a: {S}, b: {S})", ["for v in b:", "    try:", "        a.remove(v)",
                                                       "    except:", "        pass"]),
        "symmetric_difference_update": ("(mut a: {S}, b: {S})", [
            "var result = {S}()", "for v in a:", "    if v not in b:", "        result.add(v)",
            "for v in b:", "    if v not in a:", "        result.add(v)", "a = result^"]),
        "issubset": ("(a: {S}, b: {S}) -> Bool", ["if len(a) > len(b):", "    return False", "for v in a:",
                                                  "    if v not in b:", "        return False", "return True"]),
        "issuperset": ("(a: {S}, b: {S}) -> Bool", ["if len(a) < len(b):", "    return False", "for v in b:",
                                                    "    if v not in a:", "        return False", "return True"]),
        "isdisjoint": ("(a: {S}, b: {S}) -> Bool", ["for v in a:", "    if v in b:", "        return False",
                                                    "return True"]),
        "m2v_eq": ("(a: {S}, b: {S}) -> Bool", ["if len(a) != len(b):", "    return False", "for v in a:",
                                                "    if v not in b:", "        return False", "return True"]),
        "m2v_lt": ("(a: {S}, b: {S}) -> Bool", ["if len(a) >= len(b):", "    return False", "for v in a:",
                                                "    if v not in b:", "        return False", "return True"]),
        "m2v_gt": ("(a: {S}, b: {S}) -> Bool", ["if len(a) <= len(b):", "    return False", "for v in b:",
                                                "    if v not in a:", "        return False", "return True"]),
    }
    SET_HELPERS = set(SET_BODIES)

    def set_helper(self, name: str, kt: RType) -> FnSig:
        key = re.sub(r"\W", "_", kt.rust())
        sig_t, body = self.SET_BODIES[name]
        S, T = f"Set[{kt}]", str(kt)
        text = (f"def m2v_set_{name}_{key}" + sig_t.replace("{S}", S).replace("{T}", T) + ":\n"
                + "".join("    " + ln.replace("{S}", S).replace("{T}", T) + "\n" for ln in body))
        return self.mojo_helper(f"m2v_set_{name}_{key}", text)

    def list_index(self, f: A.Attribute, lt: RType, e: A.Call, ctx: Ctx) -> tuple[str, RType]:
        """`xs.try_index(v, start=0, stop=None)` / `xs.index(...)` (raises "ValueError: Given element is not in
        list"): the stdlib body (std/collections/list.mojo; negative bounds count from the end, both clipped)."""
        sp, et = e.span, lt.args[0]
        args = list(e.args) + [None] * (3 - len(e.args))
        if len(e.args) > 3 or not e.args:
            raise err(sp, f"List.{f.attr}(value, start, stop)")
        for k, v in e.kwargs:
            if k not in ("start", "stop") or args[("value", "start", "stop").index(k)] is not None:
                raise err(sp, f"List.{f.attr}: argument `{k}`")
            args[("value", "start", "stop").index(k)] = v
        start = args[1] if args[1] is not None else A.IntLit(sp, 0)
        stop = args[2]
        has_stop = not (stop is None or isinstance(stop, A.NoneLit))
        tn = str(et)
        key = re.sub(r"\W", "_", et.rust())
        try_text = f"""def m2v_try_index_{key}(xs: List[{tn}], value: {tn}, start: Int, stop: Int, has_stop: Bool) -> Optional[Int]:
    var n = len(xs)
    var a = start
    var b = n
    if has_stop:
        b = stop
    if a < 0:
        a += n
    if b < 0:
        b += n
    if a < 0:
        a = 0
    if a > n:
        a = n
    if b < 0:
        b = 0
    if b > n:
        b = n
    for i in range(a, b):
        if xs[i] == value:
            return i
    return None
"""
        tsig = self.mojo_helper(f"m2v_try_index_{key}", try_text)
        call_args = [f.value, args[0], start, stop if has_stop else A.IntLit(sp, 0), A.BoolLit(sp, has_stop)]
        if f.attr == "try_index":
            return self.user_call(tsig, call_args, [], ctx, sp)
        idx_text = f"""def m2v_index_{key}(xs: List[{tn}], value: {tn}, start: Int, stop: Int, has_stop: Bool) raises -> Int:
    var r = m2v_try_index_{key}(xs, value, start, stop, has_stop)
    if not r:
        raise Error("ValueError: Given element is not in list")
    return r.value()
"""
        isig = self.mojo_helper(f"m2v_index_{key}", idx_text)
        if f"m2v_try_index_{key}" not in self.fns:
            self.fns[f"m2v_try_index_{key}"] = [tsig]
        return self.user_call(isig, call_args, [], ctx, sp)
