"""Emitter mixin: Loops and errors (`raise`, `try`, `with`)."""

from __future__ import annotations

import re

from dataclasses import replace
from typing import Callable, Optional, Union

from .. import apilog, ast as A
from ..parse import Span
from ..types import BOOL, BYTE, ERROR, INT, SPECINT, SPECNAT, UNIT, RType, int_type, list_of
from .common import (Ctx, FnSig, LoopFrame, PreludeRaise, StructInfo, TranslateError, TryFrame, Var, err, rname,
                     rust_str)


class LoopsMixin:
    # ------------------------------------------------------------- loops

    def loop_specs(self, ctx: Ctx, specs: A.LoopSpecs, auto_inv: list[str], auto_dec: Optional[str]) -> list[tuple[str, Optional[Span]]]:
        """Emit the loop's invariant/decreases clauses; return the `loop_ensures` assertions for after the loop.

        Loops are emitted under `loop_isolation(false)`, where facts at each `break` flow past the loop and a
        plain `invariant` only has to hold at the loop head (see docs/semantics-facts.md, Verus constraints).
        """
        inv = [(a, None) for a in auto_inv] + self.clause_codes(specs.invariants, ctx, "invariant")
        dec = self.clause_codes(specs.decreases, ctx, "decreases") if specs.decreases else []
        self.indent += 1
        if inv:
            self.line("invariant")
            self.indent += 1
            for code, sp in inv:
                self.line(code + ",", sp)
            self.indent -= 1
        if dec:
            self.line("decreases")
            self.indent += 1
            for code, sp in dec:
                self.line(code + ",", sp)
            self.indent -= 1
        elif auto_dec:
            self.line("decreases")
            self.line(f"    {auto_dec},")
        self.indent -= 1
        return self.clause_codes(specs.ensures, ctx, "assert")

    def after_loop(self, ensures: list[tuple[str, Optional[Span]]]) -> None:
        for code, sp in ensures:
            self.line(f"assert({code});", sp)

    def loop_body(self, ctx: Ctx, frame: LoopFrame, emit_body: Callable[[], None]) -> None:
        ctx.loop_stack.append(frame)
        try:
            emit_body()
        finally:
            ctx.loop_stack.pop()

    def loop_else_prefix(self, orelse: list[A.Stmt], ctx: Ctx, sp: Span) -> Optional[str]:
        if not orelse:
            return None
        flag = ctx.fresh("broke")
        self.line(f"let mut {flag}: bool = false;", sp)
        return flag

    def loop_else_suffix(self, flag: Optional[str], orelse: list[A.Stmt], ctx: Ctx) -> None:
        if flag is None:
            return
        self.line(f"if !{flag} {{")
        self.indent += 1
        self.block(orelse, ctx)
        self.indent -= 1
        self.line("}")

    def hoisted_condition(self, s, ex: TranslateError) -> Optional[list[A.Stmt]]:
        """`if c:` / `while c:` whose condition makes a raising call (`while name := input()`): when nothing in
        the condition is short-circuited (no `and`/`or`/`if` expression), evaluating the whole condition first is
        the same: `var t = c; if t:`, and `while True: var t = c; if not t: break; ...` (a `while` without
        `else`)."""
        if "raising call" not in str(ex) or "inside a condition" not in str(ex):
            return None
        found: list[bool] = []
        A.transform(s.test, lambda x: found.append(True) if isinstance(x, (A.BoolOp, A.IfExp)) else None)
        if found:
            return None
        sp = s.span
        tmp = f"m2v_cond_{sp.line}_{sp.col}"
        decl = A.VarDecl(sp, tmp, A.TypeRef("Bool", [], sp), A.Call(sp, A.Name(sp, "Bool"), [s.test]))
        if isinstance(s, A.If):
            return [decl, replace(s, test=A.Name(sp, tmp))]
        if s.orelse:
            return None
        check = A.If(sp, A.UnaryOp(sp, "not", A.Name(sp, tmp)), [A.Break(sp)], [])
        return [replace(s, test=A.BoolLit(sp, True), body=[decl, check] + list(s.body))]

    def while_stmt(self, s: A.While, ctx: Ctx) -> None:
        flag = self.loop_else_prefix(s.orelse, ctx, s.span)
        ctx.no_hoist += 1
        try:
            cond = self.cond(s.test, ctx)
        finally:
            ctx.no_hoist -= 1
        label = ctx.fresh("loop")
        rinv = self.region_len_invariants(ctx, s.span)
        self.line(f"'{label}: while {cond}", s.span)
        ens = self.loop_specs(ctx, s.specs, rinv + self.wf_loop_invariants(s.body, ctx), None)
        self.line("{")
        self.indent += 1
        self.loop_body(ctx, LoopFrame(flag, label=label), lambda: self.block(s.body, ctx))
        self.indent -= 1
        # `;`: a block emitted right after the loop (a lowered `for`) would otherwise parse as part of the loop
        self.line("};")
        self.after_loop(ens)
        self.loop_else_suffix(flag, s.orelse, ctx)

    def for_tuple(self, s: A.For, ctx: Ctx) -> A.For:
        """`for i, x in enumerate(xs)` and `for a, b in zip(xs, ys)` over List/Array variables: an index loop
        whose names are references to the elements (Mojo's iterators yield references), up to the shorter length
        for zip (Mojo's zip stops at the shortest)."""
        it, sp = s.iter, s.span
        if not (isinstance(it, A.Call) and isinstance(it.func, A.Name) and it.func.id in ("enumerate", "zip")
                and ctx.lookup(it.func.id) is None and it.func.id not in self.fns and not it.kwargs
                and not it.params):
            et = self.peek_type(it, ctx)
            if et is not None and et.kind in ("list", "array") and et.args[0].kind == "tuple" \
                    and len(et.args[0].args) == len(s.targets) and s.target_kind == "plain":
                # `for a, b in pairs` over tuples: one element per iteration, its fields bound to the names
                tmp = f"m2v_tup_{sp.line}_{sp.col}"
                binds: list[A.Stmt] = [A.VarDecl(sp, n, None, A.Subscript(sp, A.Name(sp, tmp), [A.IntLit(sp, k)]))
                                       for k, n in enumerate(s.targets) if n != "_"]
                return replace(s, target=tmp, targets=[], body=binds + list(s.body))
            raise err(sp, "a `for` with several names iterates enumerate(...) or zip(...) of List variables")
        if s.orelse:
            raise err(sp, "`for ... else` over enumerate/zip (Mojo 1.2 can skip the `else`; use a flag)")
        seqs = it.args
        for a in seqs:
            t = self.peek_type(a, ctx) if isinstance(a, A.Name) else None
            if t is None or t.kind not in ("list", "array"):
                raise err(sp, f"{it.func.id}(...) of something other than a List or Array variable")
        if it.func.id == "enumerate":
            if len(seqs) != 1 or len(s.targets) != 2:
                raise err(sp, "`for i, x in enumerate(xs)` takes one List and two names")
            idx, refs = s.targets[0], [(s.targets[1], seqs[0])]
            bound: A.Expr = A.Call(sp, A.Name(sp, "len"), [seqs[0]])
        else:
            if len(seqs) != len(s.targets) or len(seqs) not in (2, 3):
                raise err(sp, "`for a, b in zip(xs, ys)` takes one name per List (2 or 3)")
            idx, refs = ctx.fresh("zip_k"), list(zip(s.targets, seqs))
            bound = A.Call(sp, A.Name(sp, "len"), [seqs[0]])
            for a in seqs[1:]:
                bound = A.Call(sp, A.Name(sp, "min"), [bound, A.Call(sp, A.Name(sp, "len"), [a])])
        head = [A.VarDecl(sp, n, None, A.Subscript(sp, a, [A.Name(sp, idx)]), is_ref=True) for n, a in refs]
        return A.For(sp, idx, A.Call(sp, A.Name(sp, "range"), [bound]), head + s.body, [], s.specs)

    def for_stmt(self, s: A.For, ctx: Ctx) -> None:
        if apilog.LOG and not self._peeking:
            it_ = s.iter
            if isinstance(it_, A.Call) and isinstance(it_.func, A.Name) and it_.func.id in (
                    "range", "reversed", "enumerate", "zip") and ctx.lookup(it_.func.id) is None:
                self.apihits.add(apilog.resolve(it_.func.id), "precise")
                it_ = it_.args[0] if it_.args and it_.func.id != "range" else None
            if it_ is not None:
                t_ = self.peek_type(it_, ctx)
                self.apihits.method(self.api_owner(t_), "__iter__", self.api_tier(t_))
        if s.target_kind == "ref" and isinstance(s.iter, A.Name):
            iv = ctx.lookup(s.iter.id)
            if iv is not None and (iv.conv in ("read", "loopvar") or not iv.mutable) and not self.mutates_name(s.target, s.body):
                # `for ref a in xs` over an immutable List, never writing through `a`: the same as reading each element
                s = replace(s, target_kind="plain")
        if isinstance(s.iter, A.Name) and ctx.lookup(s.iter.id) is None and isinstance(self.tenv.get(s.iter.id), tuple) \
                and not s.orelse and not s.targets:
            # `for v in pack` over a variadic compile-time parameter: unrolled, v a compile-time value in each copy
            self.comptime_for(A.ComptimeFor(s.span, s.target, s.iter, s.body), ctx)
            return
        if s.targets:
            s = self.for_tuple(s, ctx)
        if not ctx.in_spec and self.is_span_expr(s.iter, ctx):
            self.for_span(s, ctx)
            return
        if self.parallel_for(s, ctx):
            return
        it = s.iter
        if isinstance(it, A.Call) and isinstance(it.func, A.Name) and it.func.id == "reversed" \
                and ctx.lookup("reversed") is None and "reversed" not in self.fns and len(it.args) == 1 \
                and not it.kwargs and not it.params:
            sp, a0 = it.span, it.args[0]
            one, neg = A.IntLit(sp, 1), A.UnaryOp(sp, "-", A.IntLit(sp, 1))
            if isinstance(a0, A.Call) and isinstance(a0.func, A.Name) and a0.func.id == "range" \
                    and ctx.lookup("range") is None and len(a0.args) in (1, 2) and not a0.kwargs \
                    and all(self._effect_free(x) for x in a0.args):
                # `reversed(range(a, b))`: range(b - 1, a - 1, -1)
                lo = a0.args[0] if len(a0.args) == 2 else A.IntLit(sp, 0)
                hi = a0.args[-1]
                rng = A.Call(sp, A.Name(sp, "range"), [A.BinOp(sp, "-", hi, one), A.BinOp(sp, "-", lo, one), neg])
                return self.for_stmt(replace(s, iter=rng), ctx)
            t_ = self.peek_type(a0, ctx) if isinstance(a0, A.Name) else None
            if t_ is not None and t_.kind in ("list", "array") and not s.orelse:
                # `for x in reversed(xs)`: the elements from last to first, by index (xs is not resized meanwhile)
                k = ctx.fresh("rev_k")
                rng = A.Call(sp, A.Name(sp, "range"), [A.BinOp(sp, "-", A.Call(sp, A.Name(sp, "len"), [a0]), one), neg, neg])
                head = [A.VarDecl(sp, s.target, None, A.Subscript(sp, a0, [A.Name(sp, k)]),
                                  is_ref=s.target_kind == "ref")]
                return self.for_stmt(replace(s, target=k, target_kind="plain", iter=rng, body=head + list(s.body)), ctx)
            raise err(sp, "reversed(...) of range(n), range(a, b), or a List/Array variable")
        if isinstance(it, A.Call) and isinstance(it.func, A.Name) and it.func.id == "range" \
                and ctx.lookup("range") is None and "range" not in self.fns and "range" not in self.generic_fns:
            if s.target_kind == "ref":
                raise err(s.span, "`for ref` over a range")
            self.for_range(s, it, ctx)
        elif self.iter_struct(it, ctx) is not None:
            self.for_iter(s, ctx)
        else:
            self.for_each(s, ctx)

    def iter_struct(self, it: A.Expr, ctx: Ctx) -> Optional[StructInfo]:
        saved_pre, saved_tmp, saved_pend = list(ctx.pre), ctx.tmp, dict(ctx.pending)
        try:
            _, t = self.expr(it, ctx)
        except TranslateError:
            return None
        finally:
            ctx.pre, ctx.tmp, ctx.pending = saved_pre, saved_tmp, saved_pend
        if t.kind == "struct" and "__iter__" in self.structs[t.name].methods:
            return self.structs[t.name]
        return None

    def for_iter(self, s: A.For, ctx: Ctx) -> None:
        """`for x in obj` over a user iterable: `it = obj.__iter__()`, then `__next__()` until StopIteration.

        Termination comes from the iterator's `@measure` (each successful `__next__` decreases it); without
        one the enclosing function must be @partial. `loop_iter()` names the iterator in invariants."""
        if s.target_kind == "ref":
            raise err(s.span, "`for ref` over a user iterator")
        sp = s.span
        itc, itt = self.expr(A.Call(sp, A.Attribute(sp, s.iter, "__iter__"), []), ctx)
        if itt.kind != "struct" or "__next__" not in self.structs[itt.name].methods:
            raise err(sp, f"`__iter__` returns {itt}, which has no `__next__`")
        info = self.structs[itt.name]
        nexts = [g for g in info.methods["__next__"] if len(g.params) == 1 and g.params[0].conv == "mut"]
        if len(nexts) != 1 or not nexts[0].raises or nexts[0].err != RType("struct", "StopIteration"):
            raise err(sp, f"`{itt.name}.__next__` must be `def __next__(mut self) raises StopIteration -> T`")
        nxt = nexts[0]
        et = nxt.ret
        sig = ctx.sig
        partial = sig is not None and "partial" in sig.decl.specs.flags
        if info.decl.measure is None and not partial and not s.specs.decreases:
            raise err(sp, f"iterator `{itt.name}` has no @measure(...): termination cannot be shown "
                          "(add one, or mark the function @partial)")
        if s.orelse and "TrivialRegisterPassable" in info.traits:
            # Mojo 1.2's -O3 pipeline deletes the `else` of a loop over a register-
            # passable iterator whose raising `__next__` is inlined (how `range` loses it); only some programs
            raise err(sp, f"`for ... else` over the register-passable iterator `{itt.name}` (Mojo 1.2 can skip "
                          "the `else` block when optimizing; use a flag)")
        flag = self.loop_else_prefix(s.orelse, ctx, sp)
        it, label, v = ctx.fresh("it"), ctx.fresh("loop"), ctx.fresh("nx")
        self.line("{", sp)
        self.indent += 1
        self.line(f"let mut {it}: {itt.rust()} = {itc};", sp)
        ctx.scopes.append({it: Var(it, itt, "local")})
        frame = LoopFrame(flag, None, label)
        setattr(frame, "iter_var", it)
        auto_inv = ([f"{it}.wf()"] if self.has_wf(itt) else []) + self.wf_loop_invariants(s.body, ctx)
        dec = f"{it}.m2v_measure()" if info.decl.measure is not None else None
        self.line(f"'{label}: loop", sp)
        ctx.loop_stack.append(frame)
        try:
            ens = self.loop_specs(ctx, s.specs, auto_inv, dec)
        finally:
            ctx.loop_stack.pop()
        self.line("{")
        self.indent += 1
        callee = f"{rname(itt.name)}::{nxt.rust}"
        self.line(f"let {v}: {et.rust()} = match {callee}(&mut {it}) {{ Ok(x) => x, Err(_) => {{ break; }} }};", sp)
        target = rname(s.target)
        mut = "mut " if s.target_kind == "var" else ""
        self.line(f"let {mut}{target}: {et.rust()} = {v};", sp)
        var = Var(target, et, "local" if mut else "loopvar", mutable=bool(mut))

        def body() -> None:
            ctx.scopes.append({s.target: var})
            ctx.frozen.add(it)
            try:
                self.block(s.body, ctx)
            finally:
                ctx.frozen.discard(it)
                ctx.scopes.pop()
        self.loop_body(ctx, frame, body)
        self.indent -= 1
        self.line("}")
        self.after_loop(ens)
        ctx.scopes.pop()
        self.indent -= 1
        self.line("}")
        self.loop_else_suffix(flag, s.orelse, ctx)

    def for_range(self, s: A.For, it: A.Call, ctx: Ctx) -> None:
        """`for i in range(a, b[, step])` as a counter loop (P7).

        Inside `invariant(...)`, the loop variable denotes the index of the *next* iteration (the Dafny/Verus
        convention). Steps other than 1 use an i128 counter so stepping past the bound cannot overflow. A runtime
        step selects an ascending or descending loop at run time; a zero step runs nothing (Mojo 1.1+)."""
        if it.kwargs or not 1 <= len(it.args) <= 3:
            raise err(it.span, "range(...) takes 1 to 3 arguments")
        step: Union[int, str] = 1
        step_code = None
        if len(it.args) == 3:
            st = it.args[2]
            try:
                v = self.const_eval(st)
                if isinstance(v, bool):
                    raise err(st.span, "range step must be an integer")
                step = v
            except TranslateError:
                step_code, stt = self.expr(st, ctx, want=INT)
                if stt != INT:
                    raise err(st.span, "range step must be Int")
                step = "runtime"
        if len(it.args) == 1:
            hi_code, hi_t = self.expr(it.args[0], ctx, want=INT)
            lo_code, lo_t = (f"0{hi_t.int_info.rust}" if hi_t.is_int else "0i64"), hi_t
        else:
            if isinstance(it.args[0], A.IntLit) and not isinstance(it.args[1], A.IntLit):
                hi_code, hi_t = self.expr(it.args[1], ctx, want=INT)
                lo_code, lo_t = self.expr(it.args[0], ctx, want=hi_t)
            else:
                lo_code, lo_t = self.expr(it.args[0], ctx, want=INT)
                hi_code, hi_t = self.expr(it.args[1], ctx, want=lo_t)
        # Mojo's range over any integer type yields values of that type (observed: `range(UInt32(n))`)
        if lo_t != hi_t or not lo_t.is_int:
            raise err(it.span, f"range bounds must have one integer type (got {lo_t} and {hi_t})")
        if lo_t != INT and step != 1:
            raise err(it.span, "range with a step over a non-Int type")
        flag = self.loop_else_prefix(s.orelse, ctx, s.span)
        lo, hi = ctx.fresh("lo"), ctx.fresh("hi")
        rt = lo_t.int_info.rust
        self.line("{", s.span)
        self.indent += 1
        self.line(f"let {lo}: {rt} = {lo_code};", it.span)
        self.line(f"let {hi}: {rt} = {hi_code};", it.span)
        if step == "runtime":
            stv = ctx.fresh("step")
            self.line(f"let {stv}: i64 = {step_code};", it.span)
            self.line(f"if {stv} > 0 {{")
            self.indent += 1
            self.range_loop(s, ctx, lo, hi, ("up", stv), flag)
            self.indent -= 1
            self.line(f"}} else if {stv} < 0 {{")
            self.indent += 1
            self.range_loop(s, ctx, lo, hi, ("down", stv), flag)
            self.indent -= 1
            self.line("}")
        elif step != 0:
            self.range_loop(s, ctx, lo, hi, step, flag, lo_t)  # type: ignore[arg-type]
        self.indent -= 1
        self.line("}")
        self.loop_else_suffix(flag, s.orelse, ctx)

    def range_loop(self, s: A.For, ctx: Ctx, lo: str, hi: str, step: Union[int, tuple[str, str]],
                   flag: Optional[str], it_t: RType = INT) -> None:
        k, label = ctx.fresh("k"), ctx.fresh("loop")
        if isinstance(step, tuple):
            direction, stv = step
            wide, up = True, direction == "up"
            step_s, step_spec = f"({stv} as i128)", f"({stv} as int)"
        else:
            wide, up = step != 1, step > 0
            step_s, step_spec = f"{step}i128" if step != 1 else f"1{it_t.int_info.rust}", f"{step}int"
        nt = it_t.int_info.rust  # the loop variable's type (step 1 only for non-Int types)
        kt = "i128" if wide else nt
        kvar_t = int_type("Int128") if wide else it_t
        self.line(f"let mut {k}: {kt} = {lo} as {kt};" if wide else f"let mut {k}: {nt} = {lo};", s.span)
        hi_k = f"({hi} as i128)" if wide else hi
        K, LO, HI = f"({k} as int)", f"({lo} as int)", f"({hi} as int)"
        if up:
            cond = f"{k} < {hi_k}"
            auto = [f"{LO} <= {K}", f"{LO} <= {HI} ==> {K} <= {HI} + {step_spec} - 1int",
                    f"{LO} > {HI} ==> {K} == {LO}"]
            dec = f"{HI} + {step_spec} - 1int - {K}"  # stays >= 0 even after the last step overshoots
        else:
            cond = f"{k} > {hi_k}"
            auto = [f"{K} <= {LO}", f"{LO} >= {HI} ==> {K} >= {HI} + {step_spec} + 1int",
                    f"{LO} < {HI} ==> {K} == {LO}"]
            dec = f"{K} - {HI} - {step_spec} - 1int"
        if isinstance(step, tuple):
            auto.append(f"{step[1]} > 0" if up else f"{step[1]} < 0")
        auto += self.wf_loop_invariants(s.body, ctx)
        auto += self.region_len_invariants(ctx, s.span)
        ctx.scopes.append({s.target: Var(k, kvar_t, "loopvar", mutable=False)})
        self.line(f"'{label}: while {cond}", s.span)
        span_frame = getattr(s, "span_index", False)
        if span_frame:
            ctx.loop_stack.append(LoopFrame(flag, k, label))  # loop_index() in a desugared `for x in span`
        try:
            ens = self.loop_specs(ctx, s.specs, auto, dec)
        finally:
            if span_frame:
                ctx.loop_stack.pop()
        ctx.scopes.pop()
        self.line("{")
        self.indent += 1
        target = rname(s.target)
        mut = "mut " if s.target_kind == "var" else ""
        self.line(f"let {mut}{target}: i64 = {k} as i64;" if wide else f"let {mut}{target}: {nt} = {k};", s.span)
        self.line(f"{k} = {k} + {step_s};", s.span)

        def body() -> None:
            ctx.scopes.append({s.target: Var(target, it_t, "local" if mut else "loopvar", mutable=bool(mut))})
            try:
                self.block(s.body, ctx)
            finally:
                ctx.scopes.pop()
        # a desugared `for x in span` loop: loop_index() is the counter
        self.loop_body(ctx, LoopFrame(flag, k if getattr(s, "span_index", False) else None, label=label), body)
        self.indent -= 1
        self.line("}")
        self.after_loop(ens)

    def for_each(self, s: A.For, ctx: Ctx) -> None:
        """`for x in xs` over a List or Array, as an index loop. `xs` cannot be resized in the body.

        `for ref x in xs` writes through: `x = v` becomes an element write, reads see the current element.
        Non-trivial elements are bound by reference."""
        it_ = self.peek_type(s.iter, ctx)
        if it_ is not None and it_.kind == "struct" and it_.name in self.structs \
                and "m2v_iter_items" in self.structs[it_.name].methods:
            if s.target_kind == "ref":
                raise err(s.span, f"`for ref` over {it_} (an opaque collection: read-only iteration)")
            items = A.Call(s.iter.span, A.Attribute(s.iter.span, s.iter, "m2v_iter_items"), [])
            return self.for_each(replace(s, iter=items), ctx)
        root = s.iter
        ab = self.as_bytes_base(s.iter, ctx)
        if ab is not None:
            # `for b in s.as_bytes()`: the String's bytes, read-only
            if s.target_kind == "ref":
                raise err(s.span, "`for ref` over String bytes")
            root = s.iter.func.value  # type: ignore[union-attr]
        view = None
        if ab is None and isinstance(s.iter, A.Call) and isinstance(s.iter.func, A.Attribute) \
                and s.iter.func.attr in ("keys", "values", "items") and not s.iter.args:
            dc, dt = self.expr(s.iter.func.value, ctx)
            if dt.kind == "dict":
                view = s.iter.func.attr
                root = s.iter.func.value
        while isinstance(root, A.Attribute):
            root = root.value
        if not isinstance(root, A.Name) and s.target_kind != "ref" and ab is None and view is None:
            # `for x in f()`: Mojo evaluates the iterable once and keeps it for the loop; so does a fresh local
            tmp = ctx.fresh("iter")
            self.line("{", s.span)
            self.indent += 1
            ctx.scopes.append({})
            try:
                self.stmt(A.VarDecl(s.span, tmp, None, s.iter), ctx)
                self.for_each(replace(s, iter=A.Name(s.span, tmp)), ctx)
            finally:
                ctx.scopes.pop()
                self.indent -= 1
            self.line("}")
            return
        if not isinstance(root, A.Name):
            raise err(s.iter.span, "iterating over an expression (bind it to a variable first)")
        if view is None:
            code, t = (f"{ab[0]}.bytes", list_of(BYTE)) if ab is not None else self.expr(s.iter, ctx)
        else:
            code, t = dc, dt
        if t.kind in ("dict", "set"):
            self.for_keys(s, code, t, view or "keys", root, ctx)  # type: ignore[arg-type]
            return
        if t.kind == "string" and not ctx.in_spec:
            if s.target_kind == "ref":
                raise err(s.span, "`for ref` over a String")
            # `for c in s`: a StringSlice per codepoint (Mojo 1.2), modeled by a String of its bytes
            items = A.Call(s.iter.span, A.Attribute(s.iter.span, s.iter, "codepoint_slices"), [])
            return self.for_each(replace(s, iter=items), ctx)
        if t.kind in ("string", "sstr"):
            raise err(s.iter.span, "iterating over a String in a specification")
        if t.kind not in ("list", "array"):
            raise err(s.iter.span, f"iterating over {t} (only List and Array)")
        et = t.args[0]
        trivial = self.is_copy_type(et)
        if s.target_kind == "ref" and not trivial and not (self._copyable_field(et) and et.kind in ("string", "struct")):
            raise err(s.span, "`for ref` over non-trivial elements (assign fields through an index instead)")
        if s.target_kind == "var" and not trivial and not (self._copyable_field(et) and et.kind in (
                "string", "list", "struct", "variant")):
            raise err(s.span, "`for var` over non-trivial elements (use `.copy()` in the body)")
        place = None
        if s.target_kind == "ref":
            place, _ = self.place(s.iter, ctx)
        flag = self.loop_else_prefix(s.orelse, ctx, s.span)
        n, k, label = ctx.fresh("n"), ctx.fresh("k"), ctx.fresh("loop")
        self.line("{", s.span)
        self.indent += 1
        self.line(f"let {n}: usize = {code}.len();", s.span)
        self.line(f"let mut {k}: usize = 0;", s.span)
        rinv = self.region_len_invariants(ctx, s.span)
        self.line(f"'{label}: while {k} < {n}", s.span)
        frame = LoopFrame(flag, k, label)
        ctx.loop_stack.append(frame)
        try:
            ens = self.loop_specs(ctx, s.specs, [f"{k} <= {n}", f"{n} == {code}.len()"]
                                  + self.wf_loop_invariants(s.body, ctx) + rinv, f"{n} - {k}")
        finally:
            ctx.loop_stack.pop()
        self.line("{")
        self.indent += 1
        target = rname(s.target)
        cur = ctx.fresh("cur")
        if s.target_kind == "ref":
            self.line(f"let {cur}: usize = {k};", s.span)
            var = Var(f"{code}[{cur}]", et, "elemref", mutable=True)
            var.fnref = None
            setattr(var, "elem", (place, cur))
        elif trivial:
            mut = "mut " if s.target_kind == "var" else ""
            self.line(f"let {mut}{target}: {et.rust()} = {code}[{k}];", s.span)
            var = Var(target, et, "local" if mut else "loopvar", mutable=bool(mut))
        elif s.target_kind == "var":
            # `for var x in xs`: a mutable copy of each element (the List is unchanged)
            self.line(f"let mut {target}: {et.rust()} = {self.copy_expr(et, f'{code}[{k}]')};", s.span)
            var = Var(target, et, "local", mutable=True)
        else:
            self.line(f"let {target}: &{et.rust()} = &{code}[{k}];", s.span)
            var = Var(target, et, "read", mutable=False)
        self.line(f"{k} = {k} + 1;", s.span)

        def body() -> None:
            ctx.scopes.append({s.target: var})
            if s.target_kind != "ref":
                ctx.frozen.add(root.id)  # type: ignore[union-attr]
            try:
                self.block(s.body, ctx)
            finally:
                ctx.frozen.discard(root.id)  # type: ignore[union-attr]
                ctx.scopes.pop()
        self.loop_body(ctx, frame, body)
        self.indent -= 1
        self.line("}")
        self.after_loop(ens)
        self.indent -= 1
        self.line("}")
        self.loop_else_suffix(flag, s.orelse, ctx)

    def for_keys(self, s: A.For, code: str, t: RType, view: str, root: A.Name, ctx: Ctx) -> None:
        """`for k in d`, `d.keys()/values()/items()`, `for x in set`: insertion order (the models' `keys()`).
        The collection cannot change during the loop (Mojo forbids it through origins)."""
        if s.target_kind == "ref":
            raise err(s.span, f"`for ref` over a {t}")
        kt = t.args[0]
        vt = t.args[1] if t.kind == "dict" else None
        if vt is not None and view != "keys" and not self.is_copy_type(vt):
            raise err(s.span, "iterating over non-trivial Dict values")
        flag = self.loop_else_prefix(s.orelse, ctx, s.span)
        n, k, label = ctx.fresh("n"), ctx.fresh("k"), ctx.fresh("loop")
        self.line("{", s.span)
        self.indent += 1
        self.line(f"let {n}: usize = {code}.key_count();", s.span)
        self.line(f"let mut {k}: usize = 0;", s.span)
        self.line(f"'{label}: while {k} < {n}", s.span)
        frame = LoopFrame(flag, k, label)
        ctx.loop_stack.append(frame)
        try:
            ens = self.loop_specs(ctx, s.specs, [f"{k} <= {n}", f"{n} == {code}.keys().len()", f"{code}.wf()"]
                                  + [i for i in self.wf_loop_invariants(s.body, ctx) if i != f"{code}.wf()"],
                                  f"{n} - {k}")  # (and the invariant of the Sets/Dicts the body modifies)
        finally:
            ctx.loop_stack.pop()
        self.line("{")
        self.indent += 1
        target = rname(s.target)
        mut = "mut " if s.target_kind == "var" else ""
        key = ctx.fresh("key")
        self.line(f"let {key}: {kt.rust()} = {code}.key_at({k});", s.span)
        if view == "keys":
            self.line(f"let {mut}{target}: {kt.rust()} = {key};", s.span)
            et = kt
        else:
            assert vt is not None
            val = f"(match {code}.get(&{key}) {{ Some(v) => *v, None => unreached() }})"
            if view == "values":
                self.line(f"let {mut}{target}: {vt.rust()} = {val};", s.span)
                et = vt
            else:
                et = RType("entry", "", (kt, vt))
                v = ctx.fresh("val")  # look the value up before the key moves into the pair (String keys)
                self.line(f"let {v}: {vt.rust()} = {val};", s.span)
                self.line(f"let {mut}{target}: ({kt.rust()}, {vt.rust()}) = ({key}, {v});", s.span)
        self.line(f"{k} = {k} + 1;", s.span)
        var = Var(target, et, "local" if mut else "loopvar", mutable=bool(mut))

        def body() -> None:
            ctx.scopes.append({s.target: var})
            ctx.frozen.add(root.id)
            try:
                self.block(s.body, ctx)
            finally:
                ctx.frozen.discard(root.id)
                ctx.scopes.pop()
        self.loop_body(ctx, frame, body)
        self.indent -= 1
        self.line("}")
        self.after_loop(ens)
        self.indent -= 1
        self.line("}")
        self.loop_else_suffix(flag, s.orelse, ctx)

    # ------------------------------------------------------------- errors

    def unify_err(self, have: Optional[RType], got: RType, sp: Span) -> RType:
        if have is not None and have != got:
            raise err(sp, f"this block can raise both {have} and {got} (Mojo allows one error type)")
        return got

    def erase_error(self, evar: str, et: RType, ctx: Ctx, sp: Span) -> tuple[list[str], str]:
        """A typed (struct) error raised where `Error` is expected: Mojo converts it to an `Error` whose message is
        the value's `write_to` text."""
        if et == ERROR:
            return [], evar
        if et.kind not in ("struct", "variant"):
            raise err(sp, f"raising {et} where Error is expected")
        w, conv = ctx.fresh("ew"), ctx.fresh("ee")
        saved, ctx.pre = ctx.pre, []
        try:
            if et.kind == "variant":
                # a Variant error: the active member's `write_to` text (Variant is Writable through its members)
                ctx.pre.append((f"match &{evar} {{", sp))
                for k, m in enumerate(et.args):
                    vm = ctx.fresh("vm")
                    ctx.pre.append((f"{et.rust()}::V{k}({vm}) => {{", sp))
                    self.write_code(f"&mut {w}", vm, m, ctx, sp)
                    ctx.pre.append(("}", sp))
                ctx.pre.append(("}", sp))
            else:
                self.write_code(f"&mut {w}", f"&{evar}", et, ctx, sp)
            lines = [ln for ln, _ in ctx.pre]
        finally:
            ctx.pre = saved
        return [f"let mut {w} = MString::empty();"] + lines + [f"let {conv} = MojoError::from_mstring(&{w});"], conv

    def propagate(self, evar: str, et: RType, ctx: Ctx, sp: Span) -> list[str]:
        """Lines that send error `evar` to the innermost handler, running `finally` bodies on the way."""
        self.no_pending_exit(ctx, sp, "an operation that can raise")
        out: list[str] = []
        for i in range(len(ctx.try_stack) - 1, -1, -1):
            f = ctx.try_stack[i]
            # a `with` frame (a manager with only `__exit__(self)`): its `__exit__()` runs, then the error goes
            # on outward (observed, Mojo 1.2), like a `finally`
            if f.kind == "with_other_exit":
                raise err(sp, "an error escaping a `with` block whose manager has an error-path `__exit__` "
                              "for this error type (not modeled)")
            if ctx.dlive:
                deeper = [e for e in ctx.dlive if e.depth > getattr(f, "ddepth", 1 << 30)]
                if deeper and f.kind != "body":
                    raise err(sp, "an error leaving a `with`/`finally` block while values with destructors are live")
                if deeper:
                    out += self._dl_drop_lines(ctx, getattr(f, "ddepth"), sp)
            if f.kind == "body":
                if f.err_type == ERROR and et != ERROR:
                    conv_lines, evar = self.erase_error(evar, et, ctx, sp)
                    out += conv_lines
                    et = ERROR
                f.err_type = self.unify_err(f.err_type, et, sp)
                out += [f"{f.err_var} = Some({evar});", f"break '{f.label};"]
                return out
            if f.finally_:
                saved = ctx.try_stack
                ctx.try_stack = saved[:i]
                try:
                    out += self.capture(lambda: self.block(f.finally_, ctx))
                finally:
                    ctx.try_stack = saved
        sig = ctx.sig
        if sig is None or not sig.raises:
            raise err(sp, "unhandled error: the function is not `raises` and this is not inside `try`")
        if sig.err == ERROR and et != ERROR:
            conv_lines, evar = self.erase_error(evar, et, ctx, sp)  # `raises` (Error) calling a typed raiser
            out += conv_lines
            et = ERROR
        self.unify_err(sig.err, et, sp)
        if ctx.dlive:
            out += self._dl_drop_lines(ctx, -1, sp)  # unwinding destroys the live values
        out.append(f"return Err({evar});")
        return out

    def bit_call(self, e: A.Call, ctx: Ctx, want: Optional[RType]) -> tuple[str, RType]:
        """Phase D: std.bit on an integer scalar, as its stdlib body (bit/bit.mojo) over three verified primitives
        (`m2v_clz/ctz/popc`, on the value's bit pattern). The body's arithmetic is the program's own (checked, or
        wrapping under @wrapping), and so are its shifts (the amount must be below the bit width)."""
        name, sp = e.func.id, e.span  # type: ignore[union-attr]
        if name in self.BIT_EXACT:
            return self.bit_exact(e, ctx, want)
        if len(e.args) != 1 or e.kwargs or e.params:
            raise err(sp, f"{name} takes one argument")
        x = e.args[0]
        if ctx.in_spec and name in ("count_leading_zeros", "count_trailing_zeros", "pop_count"):
            # in a specification: the prelude's model of the operation on the argument's bit pattern (the spec the
            # executable m2v_clz/ctz/popc are verified against), for a variable of a declared integer type or an
            # explicit integer cast `UIntN(e)` / `IntN(e)`
            st = None
            if isinstance(x, A.Name) and ctx.lookup(x.id) is not None:
                st = ctx.lookup(x.id).type
            elif isinstance(x, A.Call) and isinstance(x.func, A.Name) and len(x.args) == 1 and \
                    x.func.id in ("Int", "UInt", "Int8", "Int16", "Int32", "Int64", "UInt8", "UInt16", "UInt32", "UInt64", "Byte"):
                st = int_type(x.func.id)
            if st is not None and st.is_int and st.int_info.bits <= 64:
                bits = st.int_info.bits
                inner = x.args[0] if isinstance(x, A.Call) else x
                c, _ = self.expr(inner, ctx)
                f = {"count_leading_zeros": "clz_s", "count_trailing_zeros": "ctz_s", "pop_count": "popc_s"}[name]
                return f"{f}(wrap_u{bits}(({c}) as int), {bits}nat)", SPECINT
        if not self._effect_free(x):
            raise err(sp, f"{name} of an expression with calls (bind it to a variable first)")
        t = self.peek_type(x, ctx) or want
        if t is None or not t.is_int or t.int_info.bits > 64:
            raise err(sp, f"{name} of {t} (integer scalars up to 64 bits are modeled; SIMD vectors are not)")
        n, signed = t.int_info.bits, t.int_info.signed
        L = lambda v: A.IntLit(sp, v)
        call = lambda f, a: A.Call(sp, A.Name(sp, f), [a])
        b = lambda op, l, r: A.BinOp(sp, op, l, r)
        cmp = lambda l, op, r: A.Compare(sp, l, [op], [r])
        ife = lambda c, a, o: A.IfExp(sp, c, a, o)
        typed = lambda v: A.Call(sp, A.Name(sp, t.name), [L(v)])  # a literal of x's type

        def bit_width(v: A.Expr) -> A.Expr:
            mag = ife(cmp(v, "<", L(0)), A.UnaryOp(sp, "~", v), v) if signed else v
            return b("-", typed(n), call("m2v_clz", mag))

        def log2_floor(v: A.Expr) -> A.Expr:
            res = b("-", b("-", typed(n), call("m2v_clz", v)), typed(1))
            return ife(cmp(v, "<", L(0)), typed(-1), res) if signed else res
        if name in ("count_leading_zeros", "count_trailing_zeros", "pop_count"):
            r = call({"count_leading_zeros": "m2v_clz", "count_trailing_zeros": "m2v_ctz", "pop_count": "m2v_popc"}[name], x)
        elif name == "bit_not":
            r = A.UnaryOp(sp, "~", x)
        elif name == "bit_width":
            r = bit_width(x)
        elif name == "log2_floor":
            r = log2_floor(x)
        elif name == "log2_ceil":
            r = ife(cmp(x, "<=", L(1)), typed(0), b("+", log2_floor(b("-", x, typed(1))), typed(1)))
        elif name == "next_power_of_two":
            # an unsigned x above 2^(bits-1) shifts by the full width: Mojo's result is unspecified there (observed:
            # 0 for UInt8(129), 1 for UInt16(65535)), and the shift's precondition (amount < bits) rules it out
            r = ife(cmp(x, ">", L(1)), b("<<", typed(1), bit_width(b("-", x, typed(1)))), typed(1))
        else:  # prev_power_of_two
            r = ife(cmp(x, ">", L(0)), b("<<", typed(1), b("-", bit_width(x), typed(1))), typed(0))
        return self.expr(r, ctx, want)

    def atol(self, e: A.Call, ctx: Ctx) -> tuple[str, RType]:
        """`atol(s)` and `atol(s, 10)`: other bases are not modeled."""
        base = e.args[1] if len(e.args) == 2 else dict(e.kwargs).get("base")
        if not e.args or len(e.args) > 2 or set(dict(e.kwargs)) - {"base"} or (len(e.args) == 2 and e.kwargs):
            raise err(e.span, "atol takes a string and an optional base")
        if base is not None and not (isinstance(base, A.IntLit) and base.value == 10):
            raise err(e.span, "atol with a base other than 10 is not modeled")
        code, t = self.expr(e.args[0], ctx)
        return self.atol_call(code, t, ctx, e.span)

    def atol_call(self, code: str, t: RType, ctx: Ctx, sp: Span) -> tuple[str, RType]:
        if t.kind != "string":
            raise err(sp, f"atol of {t}" if t.kind != "sstr" else "atol in a specification (it can raise)")
        return self.raising_call(f"mstr_atol(&{code})", PreludeRaise("atol", ERROR), ctx, sp), INT

    def raising_call(self, code: str, sig: "FnSig | PreludeRaise", ctx: Ctx, sp: Span) -> str:
        if ctx.in_spec:
            raise err(sp, f"calling raising function `{sig.name}` in a specification")
        if ctx.no_hoist:
            raise err(sp, f"raising call to `{sig.name}` inside a condition or short-circuit expression "
                          "(bind it to a variable first)")
        tmp, ev = ctx.fresh("r"), ctx.fresh("e")
        prop = self.propagate(ev, sig.err, ctx, sp)  # type: ignore[arg-type]
        ctx.pre.append((f"let {tmp} = match {code} {{", sp))
        ctx.pre.append((f"    Ok(v) => v,", None))
        ctx.pre.append((f"    Err({ev}) => {{", None))
        for ln in prop:
            ctx.pre.append(("        " + ln, None))
        ctx.pre.append(("    }", None))
        ctx.pre.append(("};", None))
        return tmp

    def error_value(self, e: A.Expr, ctx: Ctx) -> tuple[str, RType]:
        if isinstance(e, A.StrLit):
            return f"MojoError::new({rust_str(e.value)})", ERROR
        if isinstance(e, A.Call) and isinstance(e.func, A.Name) and e.func.id == "m2v_assertion_error":
            return "MojoError::assertion()", ERROR
        if isinstance(e, A.Call) and isinstance(e.func, A.Name) and e.func.id == "Error" and ctx.lookup("Error") is None:
            if len(e.args) != 1 or e.kwargs:
                raise err(e.span, "Error(...) takes one message")
            if isinstance(e.args[0], A.StrLit):
                return f"MojoError::new({rust_str(e.args[0].value)})", ERROR
            code, t = self.expr(e.args[0], ctx)
            if t.kind != "string":
                raise err(e.span, f"Error({t})")
            return f"MojoError::from_mstring(&{code})", ERROR
        if not isinstance(e, A.StrLit):
            saved_pre, saved_tmp, saved_pend = list(ctx.pre), ctx.tmp, dict(ctx.pending)
            try:
                is_str = self.expr(e, ctx)[1].kind == "string"
            except TranslateError:
                is_str = False
            finally:
                ctx.pre, ctx.tmp, ctx.pending = saved_pre, saved_tmp, saved_pend
            if is_str:
                code, _ = self.expr(e, ctx)
                return f"MojoError::from_mstring(&{code})", ERROR  # `raise s` with a String
        code, t = self.expr(e, ctx, consume=True)
        if t.kind not in ("error", "struct", "variant"):
            raise err(e.span, f"raising {t}")
        return code, t

    def raise_stmt(self, s: A.Raise, ctx: Ctx) -> None:
        if ctx.in_spec:
            raise err(s.span, "`raise` in a spec or proof")
        if s.exc is None:
            if not ctx.exc_stack:
                raise err(s.span, "bare `raise` outside an `except` block")
            name = ctx.exc_stack[-1]
            v = ctx.lookup(name)
            assert v is not None
            code, t = v.rust, v.type
        else:
            code, t = self.error_value(s.exc, ctx)
        ev = ctx.fresh("e")
        self.line(f"let {ev} = {code};", s.span)
        self.put_lines(self.propagate(ev, t, ctx, s.span))

    def assigned_roots(self, stmts: list[A.Stmt]) -> list[str]:
        """Names a statement list may modify (assignment targets, call arguments, method receivers); an
        over-approximation is fine: the snapshot invariant holds trivially for unmodified variables."""
        out: list[str] = []

        def root(e: object) -> Optional[str]:
            while isinstance(e, (A.Attribute, A.Subscript)):
                e = e.value
            return e.id if isinstance(e, A.Name) else None

        def add(n: Optional[str]) -> None:
            if n and n not in out:
                out.append(n)

        def walk(x: object) -> None:
            if isinstance(x, (A.Assign, A.AugAssign)):
                if isinstance(x.target, A.TupleLit):
                    for t in x.target.elts:
                        add(root(t))
                else:
                    add(root(x.target))
            if isinstance(x, A.Call):
                for a in x.args:
                    add(root(a))
                if isinstance(x.func, A.Attribute):
                    add(root(x.func.value))
            if isinstance(x, (A.Expr, A.Stmt)):
                for v in vars(x).values():
                    if isinstance(v, list):
                        for i in v:
                            if isinstance(i, tuple):
                                for j in i:
                                    walk(j)
                            else:
                                walk(i)
                    else:
                        walk(v)
        for st in stmts:
            walk(st)
        return out

    def snapshot(self, stmts: list[A.Stmt], ctx: Ctx, sp: Span) -> list[str]:
        """Ghost snapshots for a run-once loop: Verus havocs loop-modified variables at the loop head, so pin them
        to their values just before the loop (the head is reached only once, so this always holds)."""
        invs: list[str] = []
        for name in self.assigned_roots(stmts):
            v = ctx.lookup(name)
            if v is None or v.conv in ("fnref", "ghost", "bound", "result") or not (v.mutable or v.conv == "mut"):
                continue
            g = ctx.fresh("snap")
            cur = f"*{v.rust}" if v.conv == "mut" else v.rust
            if v.rust == "self" and v.conv != "var":
                cur = "*self"
            self.line(f"let ghost {g} = {cur};", sp)
            invs.append(f"{cur} == {g}")
        return invs

    def run_once(self, label: str, invs: list[str], body_lines: list[str], sp: Span) -> None:
        self.line(f"'{label}: loop", sp)
        if invs:
            self.line("    invariant")
            for i in invs:
                self.line(f"        {i},")
        self.line("    decreases 0int,")
        self.line("{")
        self.indent += 1
        self.put_lines(body_lines)
        self.line(f"break '{label};")
        self.indent -= 1
        self.line("}")

    def try_stmt(self, s: A.Try, ctx: Ctx) -> None:
        """try/except/else/finally as a run-once labeled loop plus an error variable.

        Verus has no labeled blocks; under loop_isolation(false), facts at each `break` flow past the loop.
        """
        if s.handler is None and not s.finalbody:
            raise err(s.span, "`try` needs `except` or `finally`")
        label, evar = ctx.fresh("try"), ctx.fresh("err")
        frame = TryFrame("body", evar, label, None, s.finalbody, len(ctx.loop_stack))
        setattr(frame, "ddepth", len(ctx.scopes))
        ctx.try_stack.append(frame)
        try:
            body_lines = self.capture(lambda: self.block(s.body, ctx))
        finally:
            ctx.try_stack.pop()
        et = frame.err_type or ERROR
        self.line(f"let mut {evar}: Option<{et.rust()}> = None;", s.span)
        # the error variable is assigned in the loop, so Verus havocs it at the head: pin it to None (the head is
        # reached once), or the handler loses the facts of the raising path
        invs = [f"{evar}.is_none()"] + self.snapshot(s.body, ctx, s.span)
        self.run_once(label, invs, body_lines, s.span)
        if s.handler is not None:
            post = TryFrame("post", finally_=s.finalbody, loop_depth=len(ctx.loop_stack))
            setattr(post, "ddepth", len(ctx.scopes))
            hname = s.handler_name
            bound = rname(hname) if hname else "_"
            self.line(f"match {evar} {{", s.span)
            self.indent += 1
            self.line(f"Some({bound}) => {{")
            self.indent += 1
            ctx.try_stack.append(post)
            ctx.scopes.append({hname: Var(bound, et, "local", mutable=False)} if hname else {})
            if hname:
                ctx.exc_stack.append(hname)
            try:
                self.block(s.handler, ctx)
            finally:
                if hname:
                    ctx.exc_stack.pop()
                ctx.scopes.pop()
                ctx.try_stack.pop()
            self.indent -= 1
            self.line("}")
            self.line("None => {")
            self.indent += 1
            ctx.try_stack.append(post)
            try:
                self.block(s.orelse, ctx)
            finally:
                ctx.try_stack.pop()
            self.indent -= 1
            self.line("}")
            self.indent -= 1
            self.line("}")
        elif s.orelse:
            raise err(s.span, "`try ... else` needs an `except` clause")
        self.block(s.finalbody, ctx)
        if s.handler is None:
            ev = ctx.fresh("e")
            self.line(f"match {evar} {{")
            self.line(f"    Some({ev}) => {{")
            self.indent += 2
            self.put_lines(self.propagate(ev, et, ctx, s.span))
            self.indent -= 2
            self.line("    }")
            self.line("    None => {}")
            self.line("}")

    def open_invariant_stmt(self, s: A.With, ctx: Ctx) -> None:
        """`with open_atomic_invariant(inv) as tok:` is vstd's `open_atomic_invariant!(inv => tok => { ... })`: the
        body holds the invariant's token for (at most) one atomic operation and must re-establish the predicate.
        A compare-exchange's Bool result is computed after the block (Verus allows only the atomic step inside)."""
        sp = s.span
        call = s.ctx_expr
        assert isinstance(call, A.Call)
        if len(call.args) != 1 or call.kwargs or s.target is None:
            raise err(sp, "with open_atomic_invariant(inv) as token:")
        tv = self.token_var(call.args[0], ctx)
        if tv is None or not tv[1].type.name.startswith("AtomicInvariant:"):
            raise err(sp, "open_atomic_invariant of an AtomicInvariant variable")
        inv = self.tracked_ref(tv[1], "read")
        vt = tv[1].type.args[1]
        if ctx.mode != "exec":
            raise err(sp, "opening an invariant in a proof function")
        pre: list[str] = []
        post: list[tuple[str, Span]] = []
        body: list[A.Stmt] = []
        for st in s.body:
            target, value = None, None
            if isinstance(st, A.Assign) and isinstance(st.target, A.Name):
                target, value = st.target.id, st.value
            if value is not None and isinstance(value, A.Call) and isinstance(value.func, A.Attribute) \
                    and value.func.attr in ("compare_exchange", "compare_exchange_weak"):
                tmp = ctx.fresh("cx")
                pre.append(tmp)
                body.append(A.Assign(st.span, A.Name(st.span, tmp), value))
                post.append((f"{rname(target)} = {tmp}.is_ok();", st.span))
                continue
            body.append(st)
        for tmp in pre:
            self.line(f"let {tmp};", sp)
        pn = rname(s.target)
        self.line(f"open_atomic_invariant!({inv} => {pn} => {{", sp)
        self.indent += 1
        ctx.scopes.append({s.target: Var(pn, vt, "local")})
        for tmp in pre:
            ctx.declare(tmp, Var(tmp, UNIT, "cxresult"))
        saved = getattr(ctx, "in_open_inv", False)
        setattr(ctx, "in_open_inv", True)
        try:
            self.block(body, ctx)
        finally:
            setattr(ctx, "in_open_inv", saved)
            ctx.scopes.pop()
        self.indent -= 1
        self.line("});", sp)
        for ln, lsp in post:
            self.line(ln, lsp)

    def with_stmt(self, s: A.With, ctx: Ctx) -> None:
        """`with mgr as v:` calls `__enter__`, runs the body, then `__exit__()`.

        If the manager has the error-path `__exit__(self, e: Error) -> Bool`, the body runs as a run-once loop
        (like `try`); on an error that `__exit__` is called and a `True` result suppresses the error."""
        if isinstance(s.ctx_expr, A.Call) and isinstance(s.ctx_expr.func, A.Name) and self.m2v_imported \
                and s.ctx_expr.func.id == "open_atomic_invariant" and ctx.lookup("open_atomic_invariant") is None:
            self.open_invariant_stmt(s, ctx)
            return
        code, t = self.expr(s.ctx_expr, ctx, consume=True)
        if t.kind != "struct":
            raise err(s.span, f"`with` on {t}")
        info = self.structs[t.name]
        for m in ("__enter__", "__exit__"):
            if m not in info.methods:
                raise err(s.span, f"`{t.name}` has no `{m}`")
        if not [g for g in info.methods["__exit__"] if len(g.params) == 1]:
            raise err(s.span, f"`{t.name}` needs `__exit__(self)`")
        exit_err = [g for g in info.methods["__exit__"] if len(g.params) == 2 and g.params[1].type == ERROR]
        # `__exit__[E](self, err: E) -> Bool`: called with the body's error, whatever its type
        gen_exit = [g for g in info.generic_methods.get("__exit__", []) if len(g.params) == 1 and not g.is_static]
        mgr = ctx.fresh("cm")
        self.line(f"let mut {mgr}: {t.rust()} = {code};", s.span)
        ctx.scopes.append({mgr: Var(mgr, t, "local")})
        mgr_name = A.Name(s.span, mgr)
        enter = A.Call(s.span, A.Attribute(s.span, mgr_name, "__enter__"), [])
        exit_call = A.ExprStmt(s.span, A.Call(s.span, A.Attribute(s.span, mgr_name, "__exit__"), []))
        ecode, et = self.expr(enter, ctx)
        scope: dict[str, Var] = {}
        if s.target:
            self.line(f"let {rname(s.target)}: {et.rust()} = {ecode};", s.span)
            scope[s.target] = Var(rname(s.target), et, "local", mutable=False)
        else:
            self.line(f"{ecode};", s.span)
        if not exit_err and not gen_exit:
            # only `__exit__(self)`: an error leaving the body runs it, then goes on (like a `finally`). With any
            # other `__exit__` overload (a generic or typed error one), Mojo calls that one instead: not modeled,
            # so an error escaping such a block is rejected (`propagate`).
            other_exit = any(len(g.params) != 1 for g in info.methods["__exit__"]) \
                or "__exit__" in info.generic_methods
            frame = TryFrame("with_other_exit" if other_exit else "with", finally_=[exit_call],
                             loop_depth=len(ctx.loop_stack))
            setattr(frame, "ddepth", len(ctx.scopes))
            ctx.try_stack.append(frame)
            ctx.scopes.append(scope)
            try:
                self.block(s.body, ctx)
            finally:
                ctx.scopes.pop()
                ctx.try_stack.pop()
            self.stmt(exit_call, ctx)
            ctx.scopes.pop()
            return
        label, evar = ctx.fresh("with"), ctx.fresh("err")
        frame = TryFrame("body", evar, label, None, [exit_call], len(ctx.loop_stack))
        setattr(frame, "ddepth", len(ctx.scopes))
        ctx.try_stack.append(frame)
        ctx.scopes.append(scope)
        try:
            body_lines = self.capture(lambda: self.block(s.body, ctx))
        finally:
            ctx.scopes.pop()
            ctx.try_stack.pop()
        ert = frame.err_type or ERROR
        if ert != ERROR and not gen_exit:
            raise err(s.span, "`with` error path for typed errors")
        if ert != ERROR and any(len(g.params) == 2 and g.params[1].type == ert for g in info.methods["__exit__"]):
            raise err(s.span, f"`with` error path: both a {ert} and a generic `__exit__`")
        self.line(f"let mut {evar}: Option<{ert.rust()}> = None;", s.span)
        # the error variable is assigned in the loop, so Verus havocs it at the head: pin it to None (the head is
        # reached once), or the handler loses the facts of the raising path
        invs = [f"{evar}.is_none()"] + self.snapshot(s.body, ctx, s.span)
        self.run_once(label, invs, body_lines, s.span)
        if frame.err_type is None and gen_exit and not exit_err:
            # the body cannot raise: only `__exit__(self)` can run (the generic one is never instantiated)
            self.stmt(exit_call, ctx)
            ctx.scopes.pop()
            return
        bound = ctx.fresh("e")
        self.line(f"match {evar} {{", s.span)
        self.indent += 1
        self.line("None => {")
        self.indent += 1
        self.stmt(exit_call, ctx)
        self.indent -= 1
        self.line("}")
        self.line(f"Some({bound}) => {{")
        self.indent += 1
        ctx.scopes.append({bound: Var(bound, ert, "local", mutable=False)})
        try:
            sup, st = self.expr(A.Call(s.span, A.Attribute(s.span, mgr_name, "__exit__"), [A.Name(s.span, bound)]), ctx)
            if st != BOOL:
                raise err(s.span, "error-path `__exit__` must return Bool")
            sv = ctx.fresh("sup")
            self.line(f"let {sv}: bool = {sup};", s.span)
            self.line(f"if !{sv} {{")
            self.indent += 1
            self.put_lines(self.propagate(bound, ert, ctx, s.span))
            self.indent -= 1
            self.line("}")
        finally:
            ctx.scopes.pop()
        self.indent -= 1
        self.line("}")
        self.indent -= 1
        self.line("}")
        ctx.scopes.pop()

    _BV_FIELD = re.compile(r"(?<![\w.@])((?:self|[a-z_][A-Za-z0-9_]*)(?:\.[A-Za-z_][A-Za-z0-9_]*)+)(?![\w(\[@.])")

    def _bv_bind_fields(self, code: str, facts: list[str]) -> tuple[str, list[str], list[tuple[str, str]]]:
        """Replace each struct field read (`self.cap`, `r.lo.x`) in a bit-vector assertion and its facts with a
        fresh local; returns the new code, the new facts and the bindings (local name, field read)."""
        names: dict[str, str] = {}

        def sub(m: "re.Match[str]") -> str:
            e = m.group(1)
            if e not in names:
                names[e] = f"m2v_bvf{len(names)}"
            return names[e]

        code2 = self._BV_FIELD.sub(sub, code)
        facts2 = [self._BV_FIELD.sub(sub, f) for f in facts]
        return code2, facts2, [(n, e) for e, n in names.items()]

    def spec_stmt(self, s: A.SpecStmt, ctx: Ctx) -> None:
        sp = s.span
        saved = (ctx.in_spec, ctx.spec_clause)
        ctx.in_spec = True
        if ctx.mode != "proof" or not ctx.spec_clause:
            ctx.spec_clause = "assert"
        try:
            if s.kind in ("prove", "assume"):
                if len(s.args) != 1:
                    raise err(sp, f"{s.kind}() takes one condition")
                byv = dict(s.kwargs).get("by")
                bvmode = isinstance(byv, A.Name) and byv.id == "bit_vector"
                ctx.bv += bvmode
                try:
                    code, t = self.expr(s.args[0], ctx)
                finally:
                    ctx.bv -= bvmode
                if t != BOOL:
                    raise err(sp, f"{s.kind}() needs a Bool condition")
                if s.kind == "assume":
                    self.line(f"assume({code});  // TRUSTED", sp)
                    return
                kw = dict(s.kwargs)
                by = kw.get("by")
                extra = set(kw) - {"by", "requires"}
                if extra:
                    raise err(sp, f"unknown prove() argument {sorted(extra)}")
                facts: list[str] = []
                if "requires" in kw:
                    if not (isinstance(by, A.Name) and by.id in ("nonlinear", "bit_vector")):
                        raise err(sp, "prove(..., requires=...) is only for by=nonlinear / by=bit_vector")
                    req = kw["requires"]
                    for f in (req.elts if isinstance(req, A.TupleLit) else [req]):
                        ctx.bv += bvmode
                        try:
                            fc, ft = self.expr(f, ctx)
                        finally:
                            ctx.bv -= bvmode
                        if ft != BOOL:
                            raise err(f.span, "prove(requires=...) facts must be Bool")
                        facts.append(fc)
                if by is None:
                    self.line(f"assert({code});", sp)
                elif isinstance(by, A.Name) and by.id in ("compute", "compute_only"):
                    # Verus evaluates the assertion by running the spec interpreter (compute_only: nothing else)
                    self.line(f"assert({code}) by ({by.id});", sp)
                elif isinstance(by, A.Name) and by.id in ("nonlinear", "bit_vector"):
                    # These modes see only the stated facts, not the surrounding context.
                    mode = "nonlinear_arith" if by.id == "nonlinear" else "bit_vector"
                    binds: list[tuple[str, str]] = []
                    bcode = code
                    if mode == "bit_vector":
                        # Verus's bit-vector mode cannot read a struct field: each field read is bound to a local
                        # first, and the original statement follows from the bound one in normal mode
                        bcode, facts, binds = self._bv_bind_fields(code, facts)
                    req_rs = f" requires {', '.join(facts)}" if facts else ""
                    if not binds:
                        self.line(f"assert({code}) by ({mode}){req_rs};", sp)
                    else:
                        lets = " ".join(f"let {n} = {e};" for n, e in binds)
                        body = f"{lets} assert({bcode}) by (bit_vector){req_rs}; assert({code});"
                        self.line(f"{{ {body} }}" if ctx.mode == "proof" else f"proof {{ {body} }}", sp)
                elif isinstance(by, A.Call) and isinstance(by.func, A.Name) and by.func.id in ("reveal", "reveal_with_fuel") \
                        and ctx.lookup(by.func.id) is None:
                    # the definition is visible only inside this proof (as Verus's `assert(e) by { reveal(f); }`)
                    self.line(f"assert({code}) by {{ {self.reveal_code(by.func.id, by.args, sp)}; }};", sp)
                elif isinstance(by, A.Call) and isinstance(s.args[0], A.Call) and isinstance(s.args[0].func, A.Name) \
                        and s.args[0].func.id == "forall" and ctx.lookup("forall") is None and len(s.args[0].args) == 2 \
                        and isinstance(s.args[0].args[1], A.Lambda) \
                        and self._mentions(by, {p for p, _ in s.args[0].args[1].params}):
                    # `prove(forall(T, lambda x: P), by=lemma(..x..))`: Verus's `assert forall|x| P by { lemma(..x..); }`,
                    # the lemma called for an arbitrary x (the binder is in scope in the lemma call)
                    q = s.args[0]
                    qt = self.resolve_type(A.TypeRef(q.args[0].id, [], q.args[0].span), spec_fn=True)
                    lam = q.args[1]
                    scope = {pname: Var(rname(pname), qt, "bound") for pname, _ in lam.params}
                    binders = ", ".join(f"{rname(pname)}: {qt.rust()}" for pname, _ in lam.params)
                    ctx.scopes.append(scope)
                    try:
                        lb = lam.body
                        if isinstance(lb, A.Call) and isinstance(lb.func, A.Name) and lb.func.id == "implies" \
                                and ctx.lookup("implies") is None and len(lb.args) == 2 and not lb.kwargs:
                            # `forall x. implies(A, B)`: Verus's `A implies B`, which assumes A in the `by` block (the
                            # same statement as `A ==> B`; with `==>` the lemma could not use A)
                            body = f"{self.cond(lb.args[0], ctx)} implies {self.cond(lb.args[1], ctx)}"
                        else:
                            body = self.cond(lb, ctx)
                        lemma, _ = self.expr(by, ctx)
                    finally:
                        ctx.scopes.pop()
                    self.line(f"assert forall|{binders}| {body} by {{ {lemma}; }};", sp)
                elif isinstance(by, A.Call):
                    lemma, _ = self.expr(by, ctx)
                    self.line(f"assert({code}) by {{ {lemma}; }};", sp)
                else:
                    raise err(sp, "prove(..., by=) takes nonlinear, bit_vector, compute, compute_only, reveal(f) or a lemma call")
                return
            if s.kind == "use_lemma":
                if len(s.args) != 1 or not isinstance(s.args[0], A.Call):
                    raise err(sp, "use_lemma() takes one lemma call")
                lc = s.args[0]
                if isinstance(lc.func, A.Name) and lc.func.id in self.PRELUDE_LEMMAS and ctx.lookup(lc.func.id) is None \
                        and lc.func.id not in self.fns and not lc.kwargs:
                    # a lemma the prelude proves (Verus checks its proof in every run), over mathematical integers
                    kinds = self.PRELUDE_LEMMAS[lc.func.id]
                    if isinstance(kinds, int):
                        kinds = ("int",) * kinds
                    if len(lc.args) != len(kinds):
                        raise err(sp, f"`{lc.func.id}` takes {len(kinds)} arguments")
                    spec0, ctx.in_spec = ctx.in_spec, True
                    try:
                        argc = [self.prelude_arg(a, k, lc.func.id, ctx, sp) for a, k in zip(lc.args, kinds)]
                    finally:
                        ctx.in_spec = spec0
                    code = f"{lc.func.id}({', '.join(argc)})"
                    self.line(f"{code};" if ctx.mode == "proof" else f"proof {{ {code}; }}", sp)
                    return
                code, _ = self.expr(s.args[0], ctx)
                self.line(f"{code};" if ctx.mode == "proof" else f"proof {{ {code}; }}", sp)
                return
            if s.kind in ("reveal", "reveal_with_fuel"):
                self.line(f"{self.reveal_code(s.kind, s.args, sp)};", sp)
                return
            if s.kind == "ghost":
                if len(s.args) != 1:
                    raise err(sp, "ghost() takes one expression")
                assert s.target is not None
                old_v = None if s.is_decl else ctx.lookup(s.target)
                # A fixed-width initializer (`ghost(UInt8(e))`, `ghost(~x)`, `ghost(x & m)`) keeps its width, so
                # the ghost value can take part in bit-vector reasoning.
                keep = (s.is_decl and self._fixed_init(s.args[0], ctx)) or (old_v is not None and old_v.type.is_int)
                ctx.bv += keep
                try:
                    code, t = self.expr(s.args[0], ctx)
                finally:
                    ctx.bv -= keep
                if s.is_decl:
                    gt = t if (keep and t.is_int) else (SPECINT if t.is_integral else t)
                    if gt == SPECINT and (t.is_int or t == SPECNAT):
                        code = f"({code} as int)"
                    if code == "self" and isinstance(s.args[0], A.Name):
                        sv = ctx.lookup("self")
                        if sv is not None and sv.conv == "mut":
                            code = "*self"  # `ghost(self)` in a `mut self` method: a snapshot of the value
                    self.line(f"let ghost mut {rname(s.target)}: {gt.rust()} = {code};", sp)
                    ctx.declare(s.target, Var(rname(s.target), gt, "ghost"))
                elif old_v is not None and getattr(old_v, "uninit", False) and old_v.conv == "local" \
                        and (old_v.type == t or (old_v.type.is_int and t.is_integral)):
                    # `var x: T` (never initialized in executable code) then `x = ghost(e)`: a ghost local
                    gt = old_v.type if old_v.type.is_int else (SPECINT if t.is_integral else t)
                    self.line(f"let ghost mut {rname(s.target)}: {gt.rust()} = {code};", sp)
                    ctx.declare(s.target, Var(rname(s.target), gt, "ghost"))
                else:
                    v = old_v
                    if v is None or v.conv != "ghost":
                        raise err(sp, f"`{s.target}` is not a ghost variable")
                    if v.type.is_int and t != v.type:
                        raise err(sp, f"`{s.target}` is a {v.type} ghost value: assign a {v.type} value "
                                      f"(e.g. {v.type}(...))")
                    stmt = f"{v.rust} = {code};"
                    self.line(stmt if ctx.mode == "proof" else f"proof {{ {stmt} }}", sp)
                return
            raise err(sp, f"`{s.kind}(...)` is not allowed here")
        finally:
            ctx.in_spec, ctx.spec_clause = saved
