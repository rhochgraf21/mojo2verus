"""Emitter mixin: Calls: stdlib coverage, opaque fallbacks, argument binding and overloads, and async."""

from __future__ import annotations

import functools
import json
import re
from dataclasses import replace
from typing import Optional, Union

from .. import apilog, ast as A
from ..build import build_module
from ..parse import Span
from ..types import (BOOL, BYTE, CODEPOINT, ERROR, INT, INT_TYPES, SPECINT, SPECNAT, SSTR, STRING, UNIT, WRITER,
                     RType, int_type, optional_of, seq_of, tuple_of)
from .. import stdlib_names
from .common import (BIN_ARITH, Binding, Ctx, FnRef, FnSig, GenFnRef, LocalExprConst, OLD_CLAUSES, ParamInfo,
                     PreludeRaise, SpanRec, SpanViewUse, StructInfo, TranslateError, Var, _spec_wrap,
                     _strip_as_int, binding_key, err, rname, user_defined)
from .statements import StatementsMixin


class CallsMixin:
    # ------------------------------------------------------------- calls

    def call(self, e: A.Call, ctx: Ctx, want: Optional[RType]) -> tuple[str, RType]:
        root, path = e.func, []
        while isinstance(root, (A.Attribute, A.Call)):
            path.append(root)
            root = root.value if isinstance(root, A.Attribute) else root.func
        if isinstance(root, A.ImplicitMember) and want is not None and want.kind == "struct" \
                and want.name in self.structs and not self.structs[want.name].decl.metaparams:
            # `.gray(40)`, `.red.dimmed()`: the chain starts at a member of the expected type
            base = A.Attribute(root.span, A.Name(root.span, want.name), root.attr)
            e = A.transform(e, lambda x: base if x is root else None)
        r = self._call(e, ctx, want)
        if apilog.LOG and not self._peeking:
            self.log_call(e, ctx, r[1])
        return r

    # ---- measured stdlib coverage (apilog): what the translation used, and at which level

    def api_tier(self, *ts: Optional[RType]) -> str:
        if any(t is not None and t.kind in apilog.RUN_ONLY_KINDS for t in ts):
            return "run-only"
        if any(t is not None and (t.kind == "float" or (t.kind == "struct" and t.name in self.opaque_types)
                                  or (t.kind == "simd" and t.args and t.args[0].kind == "float")) for t in ts):
            return "opaque"
        return "precise"

    def api_owner(self, t: Optional[RType]) -> Optional[str]:
        if t is None:
            return None
        if t == WRITER:
            return None  # a `Writer` argument (the trait, not a String)
        if t.kind == "struct":
            return apilog.resolve(t.name.split("[")[0], self.import_of.get(t.name)) if t.name in self.opaque_types else None
        return apilog.KIND_OWNER.get(t.kind)

    def api_name(self, n: str, ctx: Optional[Ctx]) -> Optional[str]:
        """A stdlib name as the program uses it (not a local, nor one of the program's own definitions)."""
        if ctx is not None and ctx.lookup(n) is not None:
            return None
        if n in self.structs and n not in self.opaque_types:
            return None
        if n in self.fns and not any("m2v_opaque" in g.decl.other_decorators for g in self.fns[n]):
            return None
        if n in self.traits:
            return None
        return apilog.resolve(n, self.import_of.get(n))

    def log_call(self, e: A.Call, ctx: Ctx, rt: RType) -> None:
        f = e.func
        if isinstance(f, A.Attribute):
            if isinstance(f.value, A.Name) and ctx.lookup(f.value.id) is None and not ctx.in_spec:
                q = self.api_name(f.value.id, ctx)
                if q is not None:
                    self.apihits.method(q, f.attr, self.api_tier(rt))  # `String.join(...)`, `Layout[T].single()`
                    return
            recv = self.peek_type(f.value, ctx)
            self.apihits.method(self.api_owner(recv), f.attr, self.api_tier(recv, rt))
        elif isinstance(f, A.Name):
            if f.id in self.fns:
                return  # an opaque stdlib function: `user_call` records it
            dunder = {"len": "__len__", "abs": "__abs__", "Bool": "__bool__", "Int": "__int__"}.get(f.id)
            if dunder and len(e.args) == 1 and ctx.lookup(f.id) is None:
                at_ = self.peek_type(e.args[0], ctx)
                self.apihits.method(self.api_owner(at_), dunder, self.api_tier(at_))
            q = self.api_name(f.id, ctx)
            if q is not None:
                tier = self.api_tier(rt, *[self.peek_type(a, ctx) for a in e.args])
                self.apihits.add(q, tier)
                if f.id[:1].isupper():
                    self.apihits.add(q + ".__init__", tier)
        elif isinstance(f, A.Subscript) and isinstance(f.value, A.Name):
            q = self.api_name(f.value.id, ctx)  # `List[Int](...)`, `alloc[T](n)`
            if q is not None:
                self.apihits.add(q, self.api_tier(rt))
                if f.value.id[:1].isupper():
                    self.apihits.add(q + ".__init__", self.api_tier(rt))

    def log_stmt(self, s: A.Stmt, ctx: Ctx) -> None:
        if isinstance(s, A.AugAssign) and s.op in self.BIN_DUNDERS:
            tt = self.peek_type(s.target, ctx)
            self.apihits.method(self.api_owner(tt), "__i" + self.BIN_DUNDERS[s.op][2:], self.api_tier(tt))
        elif isinstance(s, A.Assign) and isinstance(s.target, A.Subscript) and s.target.index:
            bt = self.peek_type(s.target.value, ctx)
            self.apihits.method(self.api_owner(bt), "__setitem__", self.api_tier(bt))
        elif isinstance(s, (A.ExprStmt, A.Discard)) and isinstance(s.value, A.Call) \
                and isinstance(s.value.func, A.Name) and s.value.func.id not in self.fns:
            q = self.api_name(s.value.func.id, ctx)
            if q is not None:
                self.apihits.add(q, "precise")  # a statement-level stdlib call (`swap(a, b)`, `debug_assert(c)`)

    def log_expr(self, e: A.Expr, ctx: Ctx, t: RType) -> None:
        if isinstance(e, A.UnaryOp) and e.op in ("-", "~"):
            ot = self.peek_type(e.operand, ctx)
            self.apihits.method(self.api_owner(ot), "__neg__" if e.op == "-" else "__invert__", self.api_tier(ot))
        if isinstance(e, A.BinOp) and e.op in self.BIN_DUNDERS:
            lt = self.peek_type(e.left, ctx)
            rt_ = self.peek_type(e.right, ctx) if isinstance(e.left, A.IntLit) else None
            if rt_ is not None and (rt_.kind == "simd" or rt_.is_int) and not isinstance(e.right, A.IntLit):
                # `2 + v`: Mojo calls the right operand's reflected method (`v.__radd__(2)`)
                self.apihits.method(self.api_owner(rt_), "__r" + self.BIN_DUNDERS[e.op][2:], self.api_tier(rt_, t))
            else:
                self.apihits.method(self.api_owner(lt), self.BIN_DUNDERS[e.op], self.api_tier(lt, t))
        elif isinstance(e, A.Subscript) and e.index:
            bt = self.peek_type(e.value, ctx)
            self.apihits.method(self.api_owner(bt), "__getitem__", self.api_tier(bt, t))
        elif isinstance(e, A.Compare):
            names = {"==": "__eq__", "!=": "__ne__", "<": "__lt__", "<=": "__le__", ">": "__gt__", ">=": "__ge__"}
            for op, rhs in zip(e.ops, e.comparators):
                if op in ("in", "not in"):
                    ct = self.peek_type(rhs, ctx)
                    self.apihits.method(self.api_owner(ct), "__contains__", self.api_tier(ct))
                elif op in names:
                    lt = self.peek_type(e.left, ctx)
                    self.apihits.method(self.api_owner(lt), names[op], self.api_tier(lt))
        elif isinstance(e, A.Attribute) and isinstance(e.value, A.Name) and ctx.lookup(e.value.id) is None:
            q = self.api_name(e.value.id, ctx)
            if q is not None:
                self.apihits.method(q, e.attr, self.api_tier(t))  # `DType.int32`, `Int.MAX`

    # ---- opaque fallback: a method of a modeled type that has no model of its own

    FALLBACK_OWNER = {"list": ("std.collections.list", "List"), "dict": ("std.collections.dict", "Dict"),
                      "set": ("std.collections.set", "Set"), "optional": ("std.collections.optional", "Optional"),
                      "string": ("std.collections.string.string", "String"), "simd": ("std.simd", "SIMD"),
                      "int": ("std.simd", "SIMD"), "bool": ("std.builtin.bool", "Bool"),
                      "codepoint": ("std.collections.string.codepoint", "Codepoint"),
                      "array": ("std.collections.array", "Array")}
    # the catch-all rejections of the method dispatchers ("X.m is not modeled", "method call on X"); other messages
    # (deliberate rejections of a modeled method's misuse) are left alone
    FALLBACK_MSG = re.compile(r"^(?:\S+: )?(?:[A-Z]\w*(?:\[[^\n]*\])?\.\w+(?: is not modeled)?"
                              r"|method call on [A-Z]\w*\b.*)$")

    def opaque_method(self, f: A.Attribute, e: A.Call, ctx: Ctx, rt: RType) -> Optional[tuple[str, RType]]:
        """`xs.m(args)` where the translator models the type (List, Dict, Set, Optional, String) but not this
        method: an opaque call of the method's real signature (from the vendored stdlib), as an opaque function
        of the receiver. Proofs assume nothing about its result; a `mut self` method may leave the receiver with
        any value (it is passed `&mut` to an `external_body` function without a specification). A run that reaches
        it stops "not comparable". Only plain values pass (`opaque_value`); a method taking or returning a span,
        a pointer or a reference is left rejected."""
        own = self.FALLBACK_OWNER.get(rt.kind)
        if own is None or rt == WRITER:
            return None
        # (a String is modeled by its bytes, as a StringSlice is, and String's methods mostly delegate to
        # StringSlice's: `StringSlice(self).m(...)`; so StringSlice's own body comes first)
        owners = ([("std.collections.string.string_span", "StringSpan")] if rt.kind == "string" else []) + [own]
        made = None
        for mod, owner in owners:
            key = (mod, owner, f.attr)
            if key not in self._fallback_cache:
                self._fallback_cache[key] = self._fallback_decls(mod, owner, f.attr)
            made = self._fallback_cache[key]
            if made:
                break
        if not made:
            return None
        header_params, decls = made
        binds: dict[str, Binding] = {"M2vSelf": rt}
        if owner == "SIMD":
            # SIMD[dtype, length]: the element type (DType parameters bind to it) and the width
            binds.update({"dtype": rt.args[0] if rt.kind == "simd" else rt,
                          "length": int(rt.name) if rt.kind == "simd" else 1})
        else:
            for k, pn in enumerate(header_params):
                if k < len(rt.args) and isinstance(rt.args[k], RType):
                    binds[pn] = rt.args[k]
            if rt.kind == "array" and len(header_params) >= 2:
                binds[header_params[1]] = int(rt.name)
        def where_ok(d: A.FuncDef) -> bool:
            try:
                return not d.where or self.where_holds(d.where, binds)
            except TranslateError:
                return False

        cands = [d for d in decls if where_ok(d) and len([p for p in d.params[1:] if p.default is None and p.kind != "kwonly"])
                 <= len(e.args) <= len([p for p in d.params[1:] if p.kind != "kwonly"])
                 and {k for k, _ in e.kwargs} <= {p.name for p in d.params[1:]}]
        if len(cands) != 1:
            return None
        d = cands[0]
        tkey = (d.name, rt.rust())
        sig = self.lifted.get(tkey) if isinstance(self.lifted, dict) else None
        if sig is None:
            tsig = self.transparent_method(mod, owner, f.attr, d, binds, rt, ctx)
            if tsig is not None:
                self.lifted[tkey] = tsig  # type: ignore[index]
                return self.user_call(tsig, [f.value] + list(e.args), list(e.kwargs), ctx, e.span)
        if sig is None:
            saved = self.tenv
            self.tenv = {**self.tenv, **binds}
            try:
                sig = self.signature(replace(d, where=[]))
                if not all(self.opaque_value(t, set()) for t in [p.type for p in sig.params] + [sig.ret]):
                    return None
            except TranslateError:
                return None
            finally:
                self.tenv = saved
            sig.rust = rname(re.sub(r"[^A-Za-z0-9_]", "_", f"m2v_opq_{rt.rust()}_{f.attr}"))
            sig.tenv = {**self.tenv, **binds}
            sig.owner = None
            self.lifted[tkey] = sig  # type: ignore[index]
            self.pending_fns.append(sig)
        return self.user_call(sig, [f.value] + list(e.args), list(e.kwargs), ctx, e.span)

    def with_wp(self, nd: A.FuncDef, sig: FnSig) -> None:
        """A single-expression stdlib body requires exactly what evaluating it needs (its weakest precondition, as
        for lambdas), so the body verifies and callers prove Mojo's own conditions (no division by zero, ...)."""
        ret = next(st for st in nd.body if isinstance(st, A.Return))
        tctx = Ctx(sig, "exec", wrapping=self.wrapping_default)
        for p in sig.params:
            tctx.declare(p.name, Var(rname(p.name), p.type, p.conv))
        # dunders called by name on built-in values become their operators first (`a.__divmod__(b)` is
        # `(a // b, a % b)`), so the precondition covers what the body really evaluates
        ret.value = A.transform(ret.value, lambda x: self.explicit_dunder(x, tctx) if isinstance(x, A.Call) else None)
        sig.decl.specs.requires.extend(self.wp(ret.value, tctx))  # type: ignore[arg-type]

    @staticmethod
    def single_return(body: list[A.Stmt]) -> bool:
        """A body that is one `return e` (after its docstring and `comptime assert`s): translated and verified as
        program code. Other stdlib bodies (loops without invariants, ...) run exactly but are not verified."""
        rest = [st for st in body if not (isinstance(st, A.ExprStmt) and isinstance(st.value, A.StrLit))
                and type(st).__name__ not in ("ComptimeAssert", "Pass")]
        return len(rest) == 1 and isinstance(rest[0], A.Return) and rest[0].value is not None

    @staticmethod
    @functools.lru_cache(maxsize=None)
    def stdlib_bit_imports(mod: str) -> frozenset:
        f = stdlib_names.module_file(mod)
        if f is None:
            return frozenset()
        out: set[str] = set()
        for m in re.finditer(r"^from std\.bit(?:\.bit)? import ([^\n(]+)$", open(f, encoding="utf-8").read(), re.M):
            out |= {x.strip().split(" as ")[0] for x in m.group(1).split(",") if x.strip()}
        return frozenset(out & StatementsMixin.BIT_NAMES)

    _string_consts: Optional[dict] = None

    def string_constants(self) -> dict:
        if CallsMixin._string_consts is None:
            CallsMixin._string_consts = stdlib_names.string_constants("std.collections.string.string", "String")
        return CallsMixin._string_consts

    def transparent_function(self, sig: FnSig, ctx: Ctx) -> Optional[FnSig]:
        """An opaque stdlib function's own body (exact at run time; verified when it is one `return e`), when it
        translates; None otherwise."""
        key = ("fn", sig.rust)
        if key in self._fallback_cache:
            return self._fallback_cache[key]
        self._fallback_cache[key] = None
        qual = self.opaque_qual(sig.decl)
        mod, _, name = qual.rpartition(".")
        if not mod.startswith("std.") or any(mp.name not in sig.tenv for mp in sig.decl.metaparams):
            return None  # (an instance with every compile-time parameter bound is translated with those bindings)
        for text in stdlib_names.function_sources(mod, name):
            try:
                parsed = build_module(text + "\n", f"<std {mod}>")
                fd: A.FuncDef = parsed.decls[0]  # type: ignore[assignment]
            except Exception:  # noqa: BLE001
                continue
            if not isinstance(fd, A.FuncDef) or len(fd.params) != len(sig.decl.params) \
                    or [mp.name for mp in fd.metaparams] != [mp.name for mp in sig.decl.metaparams] \
                    or [p.name for p in fd.params] != [p.name for p in sig.decl.params] \
                    or [str(p.type) for p in fd.params] != [str(p.type) for p in sig.decl.params]:
                continue
            nd = replace(sig.decl, body=fd.body, specs=A.FuncSpecs(), name=f"m2v_std_{name}", metaparams=[],
                         other_decorators=([] if self.single_return(fd.body) else ["m2v_exact_body"]) + [f"m2v_qual={qual}"])
            saved = (list(self.pending_fns), list(self.pending_structs), dict(self.lifted), dict(self.simd_fns),
                     list(self.req_lines), self.tenv)
            saved_bits = set(self.bit_names)
            self.bit_names |= self.stdlib_bit_imports(mod)  # the module's own `from std.bit import ...`
            self.tenv = dict(sig.tenv)
            try:
                tsig = self.signature(nd)
                if self.single_return(nd.body):
                    self.with_wp(nd, tsig)
                tsig.rust = rname(re.sub(r"[^A-Za-z0-9_]", "_", f"m2v_std_{sig.rust}"))
                tsig.tenv = dict(self.tenv)
                tsig.owner = None
                self.capture(lambda: self.function(tsig))
            except (TranslateError, AssertionError, KeyError, ValueError, TypeError, IndexError):
                (self.pending_fns[:], self.pending_structs[:]) = (saved[0], saved[1])
                self.lifted.clear(); self.lifted.update(saved[2])
                self.simd_fns.clear(); self.simd_fns.update(saved[3])
                self.req_lines[:] = saved[4]
                self.bit_names = saved_bits
                continue
            finally:
                self.tenv = saved[5]
            self.pending_fns.append(tsig)
            self._fallback_cache[key] = tsig
            self.bit_names = saved_bits | self.stdlib_bit_imports(mod)  # (the emitted body needs them too)
            return tsig
        return None

    def transparent_method(self, mod: str, owner: str, name: str, opaque_d: A.FuncDef, binds: dict, rt: RType,
                           ctx: Ctx) -> Optional[FnSig]:
        """The stdlib's own body of the method, translated like program code (so its meaning is Mojo's, with the
        verified semantics of what it uses), when the whole body translates; None otherwise (then it is opaque)."""
        gkey = (owner, name, rt.rust())
        if gkey in self._transparent_busy or len(self._transparent_busy) >= 4:
            return None  # a body that (transitively) uses itself, or a deep chain: opaque here
        self._transparent_busy.add(gkey)
        try:
            return self._transparent_method(mod, owner, name, opaque_d, binds, rt, ctx)
        finally:
            self._transparent_busy.discard(gkey)

    def _transparent_method(self, mod: str, owner: str, name: str, opaque_d: A.FuncDef, binds: dict, rt: RType,
                            ctx: Ctx) -> Optional[FnSig]:
        srcs = stdlib_names.method_sources(mod, owner, name)
        arity = len(opaque_d.params)
        for text in srcs:
            try:
                parsed = build_module("struct M2vSkeleton:\n" + text + "\n", f"<std {mod}>")
                fd: A.FuncDef = parsed.decls[0].methods[0]  # type: ignore[union-attr]
            except Exception:  # noqa: BLE001
                continue
            if fd.self_convention not in (None, "read", "mut") or fd.is_static or len(fd.params) + 1 != arity \
                    or fd.metaparams or fd.captures or fd.is_async:
                continue
            ren = lambda x: (A.Name(x.span, "m2v_recv") if isinstance(x, A.Name) and x.id == "self" else  # noqa: E731
                             A.Name(x.span, "M2vSelf") if isinstance(x, A.Name) and x.id == "Self" else
                             A.Name(x.span, x.attr) if isinstance(x, A.Attribute) and isinstance(x.value, A.Name)
                             and x.value.id in ("Self", "M2vSelf") and x.attr in binds else None)
            body = A.transform(fd.body, ren)
            nd = replace(opaque_d, name=f"m2v_std_{owner}_{name}", body=body, specs=A.FuncSpecs(),
                         other_decorators=[] if self.single_return(body) else ["m2v_exact_body"], where=[])
            saved = (list(self.pending_fns), list(self.pending_structs), dict(self.lifted), dict(self.simd_fns),
                     list(self.req_lines), self.tenv)
            self.tenv = {**self.tenv, **binds}
            try:
                sig = self.signature(nd)
                if self.single_return(nd.body):
                    self.with_wp(nd, sig)
                sig.rust = rname(re.sub(r"[^A-Za-z0-9_]", "_", f"m2v_std_{rt.rust()}_{name}"))
                sig.tenv = {**self.tenv}
                sig.owner = None
                body_lines = self.capture(lambda: self.function(sig))  # does the whole body translate?
                self_call = re.compile(rf"(?<![A-Za-z0-9_]){re.escape(sig.rust)}\(")
                if any(self_call.search(ln) and f"fn {sig.rust}(" not in ln for ln in body_lines):
                    raise err(nd.span, "a stdlib body that calls itself")  # (no decreases clause: opaque instead)
            except (TranslateError, AssertionError, KeyError, ValueError, TypeError, IndexError):
                (self.pending_fns[:], self.pending_structs[:]) = (saved[0], saved[1])
                self.lifted.clear(); self.lifted.update(saved[2])
                self.simd_fns.clear(); self.simd_fns.update(saved[3])
                self.req_lines[:] = saved[4]
                continue
            finally:
                self.tenv = saved[5]
            self.pending_fns.append(sig)
            return sig
        return None

    def _fallback_decls(self, mod: str, owner: str, name: str):
        src = stdlib_names.struct_source(mod, owner)
        if src is None:
            return None
        header, methods, _ = src
        try:
            hm = build_module(header + "\n    pass\n", f"<std {mod}>")
            hparams = [mp.name for mp in hm.decls[0].metaparams]  # type: ignore[union-attr]
        except Exception:  # noqa: BLE001 - any text the front end cannot read
            return None
        out = []
        for ms in methods:
            m = re.match(r"\s*(?:def|fn)\s+(\w+)", ms)
            if m is None or m.group(1) != name:
                continue
            try:
                parsed = build_module("struct M2vSkeleton:\n" + ms + "\n        ...\n", f"<std {mod}>")
                fd: A.FuncDef = parsed.decls[0].methods[0]  # type: ignore[union-attr]
            except Exception:  # noqa: BLE001
                continue
            if fd.self_convention not in (None, "read", "mut") or fd.is_static or fd.captures or fd.is_async \
                    or any(p.convention in ("ref", "out", "deinit") for p in fd.params):
                continue

            def sub_t(t: Optional[A.TypeRef]) -> Optional[A.TypeRef]:
                if t is None:
                    return None
                n = t.name
                n = "M2vSelf" if n == "Self" else (n[5:] if n.startswith("Self.") else n)
                return replace(t, name=n, args=[sub_t(a) for a in t.args], ret=sub_t(t.ret))  # type: ignore[misc]

            params = [A.Param("m2v_recv", fd.self_convention or "read", A.TypeRef("M2vSelf", [], fd.span), None,
                              fd.span)] + [replace(p, type=sub_t(p.type)) for p in fd.params]
            unself = lambda x: A.Name(x.span, x.attr) if isinstance(x, A.Attribute) and isinstance(x.value, A.Name) \
                and x.value.id in ("Self", "M2vSelf") else (A.Name(x.span, "M2vSelf") if isinstance(x, A.Name) and x.id == "Self"
                                               else None)  # noqa: E731
            nd = replace(fd, name=f"m2v_opq_{owner}_{name}", params=params, ret=sub_t(fd.ret), self_convention=None,
                         where=A.transform(fd.where, unself))
            self.make_opaque(nd, f"{mod}.{owner}.{name}", fd.span)
            out.append(nd)
        return (hparams, out) if out else None

    def _call(self, e: A.Call, ctx: Ctx, want: Optional[RType]) -> tuple[str, RType]:
        f = e.func
        if not (isinstance(f, A.Attribute) and ctx.mode == "exec" and not ctx.in_spec):
            return self._call_main(e, ctx, want)
        saved = (list(ctx.pre), ctx.tmp, dict(ctx.pending), list(ctx.dlive), set(ctx.freed))
        try:
            return self._call_main(e, ctx, want)
        except TranslateError as ex:
            if not self.FALLBACK_MSG.match(str(ex).split(": ", 1)[-1].strip()):
                raise
            ctx.pre, ctx.tmp, ctx.pending = saved[0], saved[1], saved[2]
            ctx.dlive[:] = saved[3]
            ctx.freed.clear()
            ctx.freed.update(saved[4])
            rt = self.peek_type(f.value, ctx)
            r = self.opaque_method(f, e, ctx, rt) if rt is not None else None
            if r is None:
                raise
            return r

    CODEPOINT_PREDS = {
        "is_ascii": ("range", (0, 127)), "is_ascii_digit": ("range", (48, 57)), "is_ascii_lower": ("range", (97, 122)),
        "is_ascii_upper": ("range", (65, 90)), "is_ascii_printable": ("range", (32, 126)),
        "is_posix_space": ("set", (9, 10, 11, 12, 13, 28, 29, 30, 32)),
        "is_python_space": ("set", (9, 10, 11, 12, 13, 28, 29, 30, 32, 133, 8232, 8233)),
        "utf8_byte_length": ("len", ()),
    }

    EXPLICIT_BIN = {"__add__": "+", "__sub__": "-", "__mul__": "*", "__floordiv__": "//", "__mod__": "%",
                    "__truediv__": "/", "__and__": "&", "__or__": "|", "__xor__": "^", "__lshift__": "<<",
                    "__rshift__": ">>", "__pow__": "**"}
    EXPLICIT_CMP = {"__eq__": "==", "__ne__": "!=", "__lt__": "<", "__le__": "<=", "__gt__": ">", "__ge__": ">="}
    EXPLICIT_UN = {"__neg__": "-", "__invert__": "~", "__pos__": "+"}
    EXPLICIT_BUILTIN = {"__len__": "len", "__abs__": "abs", "__int__": "Int", "__bool__": "Bool", "__str__": "String"}

    def explicit_dunder(self, e: A.Call, ctx: Ctx) -> Optional[A.Expr]:
        """`x.__add__(y)` and the other dunders called by name on a value of a built-in type: the operator (or
        builtin) they define, which is what Mojo runs."""
        f = e.func
        if not isinstance(f, A.Attribute) or e.kwargs or not f.attr.startswith("__"):
            return None
        a = f.attr
        if not (a in self.EXPLICIT_BIN or a in self.EXPLICIT_CMP or a in self.EXPLICIT_UN or a in self.EXPLICIT_BUILTIN
                or (a.startswith("__r") and "__" + a[3:] in self.EXPLICIT_BIN)
                or a in ("__getitem__", "__contains__", "__divmod__")):
            return None
        rt = self.peek_type(f.value, ctx)
        if rt is None or rt.kind in ("struct", "raw", "region", "ptr", "token"):
            return None  # (a program struct's dunder is its own method)
        x, sp, args = f.value, e.span, e.args
        if a in self.EXPLICIT_BIN and len(args) == 1:
            return A.BinOp(sp, self.EXPLICIT_BIN[a], x, args[0])
        if a.startswith("__r") and "__" + a[3:] in self.EXPLICIT_BIN and len(args) == 1:
            return A.BinOp(sp, self.EXPLICIT_BIN["__" + a[3:]], args[0], x)  # `x.__radd__(y)` is `y + x`
        if a in self.EXPLICIT_CMP and len(args) == 1:
            return A.Compare(sp, x, [self.EXPLICIT_CMP[a]], [args[0]])
        if a in self.EXPLICIT_UN and not args:
            return A.UnaryOp(sp, self.EXPLICIT_UN[a], x)
        if a in self.EXPLICIT_BUILTIN and not args:
            return A.Call(sp, A.Name(sp, self.EXPLICIT_BUILTIN[a]), [x])
        if a == "__getitem__" and len(args) == 1:
            return A.Subscript(sp, x, [args[0]])
        if a == "__contains__" and len(args) == 1:
            return A.Compare(sp, args[0], ["in"], [x])
        if a == "__divmod__" and len(args) == 1 and rt.is_int and self._effect_free(x) and self._effect_free(args[0]):
            # Int/SIMD scalar `__divmod__`: (x // y, x % y), Mojo's floor division and its remainder
            return A.TupleLit(sp, [A.BinOp(sp, "//", x, args[0]), A.BinOp(sp, "%", x, args[0])])
        return None

    # `CompilationTarget.is_x86()` and the other target queries: compile-time Bools of the host (the same rule as
    # `is_64bit`), observed with Mojo 1.2 on the machine the tests run on (docs/semantics-facts.md)
    HOST_TARGET = {"has_sse4": True, "has_avx": True, "has_avx2": True, "has_avx512f": True, "has_intel_amx": True,
                   "has_fma": True, "has_vnni": True, "has_neon": False, "has_neon_int8_dotprod": False,
                   "has_neon_int8_matmul": False, "is_x86": True, "is_arm": False, "is_riscv": False, "is_rv32": False,
                   "is_rv64": False, "is_apple_m1": False, "is_apple_m2": False, "is_apple_m3": False,
                   "is_apple_m4": False, "is_apple_m5": False, "is_apple_silicon": False, "is_neoverse_n1": False,
                   "is_linux": True, "is_macos": False}

    def _call_main(self, e: A.Call, ctx: Ctx, want: Optional[RType]) -> tuple[str, RType]:
        sp = e.span
        if isinstance(e.func, A.Attribute) and e.func.attr in self.HOST_TARGET and not e.args and not e.kwargs \
                and not e.params and ((isinstance(e.func.value, A.Name) and e.func.value.id == "CompilationTarget"
                                       and ctx.lookup("CompilationTarget") is None)
                                      or self.is_host_target(e.func.value, ctx)):
            return ("true" if self.HOST_TARGET[e.func.attr] else "false"), BOOL
        if isinstance(e.func, A.Attribute) and e.func.attr.startswith("__") and not ctx.in_spec:
            ex_ = self.explicit_dunder(e, ctx)
            if ex_ is not None:
                return self.expr(ex_, ctx, want)
        if isinstance(e.func, A.Attribute) and e.func.attr in self.DTYPE_PREDS and not e.args and not e.kwargs:
            dt_ = self.peek_type(e.func.value, ctx)
            if dt_ is not None and dt_.kind == "dtype":
                # a DType predicate of a run-time DType value: the observed table
                dc_, _ = self.expr(e.func.value, ctx)
                k = self.DTYPE_PREDS.index(e.func.attr)
                codes = [c for c, r in enumerate(self.DTYPE_TABLE) if r[1 + k]]
                v = ctx.fresh("dt")
                if ctx.in_spec:
                    return "(" + (" || ".join(f"{dc_} == {c}u8" for c in codes) or "false") + ")", BOOL
                return (f"{{ let {v}: u8 = {dc_}; " + (" || ".join(f"{v} == {c}u8" for c in codes) or "false") + " }"), BOOL
        f = e.func
        if isinstance(f, A.Attribute) and f.attr == "__deinit__" and isinstance(f.value, A.Name) and len(e.args) == 1 \
                and not e.kwargs and ctx.lookup(f.value.id) is None and not ctx.in_spec:
            try:
                dt_ = self.resolve_type(A.TypeRef(f.value.id, [], sp))
            except TranslateError:
                dt_ = None
            if dt_ is not None:
                # `T.__deinit__(value^)`: the destructor, run now (a type without one: the value just ends)
                if not isinstance(e.args[0], A.Transfer):
                    raise err(sp, "`T.__deinit__(value^)` takes the value by transfer")
                ac_, at_ = self.expr(e.args[0], ctx, want=dt_, consume=True)
                if at_ != dt_:
                    raise err(sp, f"{dt_}.__deinit__ of a {at_}")
                return (f"{ac_}.m2v_drop({self.drop_args(dt_, ctx)})" if self.has_dtor(dt_)
                        else f"{{ let _ = {ac_}; }}"), UNIT
        if isinstance(f, A.Name) and f.id.startswith("m2v_cells_") and e.args:
            return self.cells_op(f.id[10:], e, ctx)
        if isinstance(f, A.Name) and f.id == "initialized" and len(e.args) == 1 and ctx.in_spec \
                and ctx.lookup("initialized") is None and "initialized" not in self.fns:
            ct_ = self.peek_type(e.args[0], ctx)
            if ct_ is not None and ct_.kind == "cells":
                cc_, _ = self.expr(e.args[0], ctx)
                return f"m2v_cells_all_init({cc_}@)", BOOL  # every cell of an owned allocation holds a value
        if isinstance(f, A.Name) and f.id == "m2v_box" and len(e.args) == 1 and not ctx.in_spec:
            # a local whose address escapes with its origin erased (lifetimes.box_escaped_locals): a one-cell block
            # of untracked memory
            bt_ = self.resolve_type(self.type_from_expr(e.params[0])) if e.params else None
            vc_, vt_ = self.expr(e.args[0], ctx, want=bt_, consume=True)
            if bt_ is not None and vt_ != bt_:
                raise err(sp, f"initializing a {bt_} with {vt_}")
            if self.has_dtor(vt_):
                raise err(sp, "a value with a destructor whose address escapes with its origin erased")
            p_ = ctx.fresh("bx")
            ctx.pre.append((f"let {p_}: MRaw = m2v_raw_alloc::<{vt_.rust()}>(1i64, {self.heap(vt_, True, ctx)});", sp))
            ctx.pre.append((f"m2v_raw_init::<{vt_.rust()}>({p_}, 0i64, {vc_}, {self.heap(vt_, True, ctx)});", sp))
            return p_, self.raw_of(vt_)
        if isinstance(f, A.Name) and f.id in ("Dict", "Set") and e.params and not e.args and not e.kwargs \
                and ctx.lookup(f.id) is None and not ctx.in_spec:
            kt_ = self.resolve_type(A.TypeRef(f.id, [self.type_from_expr(x) for x in e.params], sp))
            if kt_.kind in ("kdict", "kset"):
                return f"{kt_.rust()}::new()", kt_  # keyed by a struct (run-time model)
        if self.keyed_types and isinstance(f, A.Attribute) and not ctx.in_spec:
            kt_ = self.peek_type(f.value, ctx)
            if kt_ is not None and kt_.kind in ("kdict", "kset"):
                rc_, _ = self.expr(f.value, ctx)
                if f.attr == "add" and kt_.kind == "kset" and len(e.args) == 1 and not e.kwargs:
                    kc_, kty_ = self.expr(e.args[0], ctx, want=kt_.args[0], consume=True)
                    if kty_ != kt_.args[0]:
                        raise err(sp, f"adding {kty_} to a Set of {kt_.args[0]}")
                    return f"{rc_}.add({kc_})", UNIT
                if f.attr == "__contains__" and len(e.args) == 1:
                    return f"{rc_}.contains({self.keyed_arg(e.args[0], kt_, ctx)})", BOOL
                if f.attr == "__len__" and not e.args:
                    return f"{rc_}.len()", INT
                raise err(sp, f"{kt_.kind[1:].capitalize()}.{f.attr} with struct keys is not modeled")
        IOPS = {"__iadd__": "+", "__isub__": "-", "__imul__": "*", "__ifloordiv__": "//", "__imod__": "%",
                "__iand__": "&", "__ior__": "|", "__ixor__": "^", "__ilshift__": "<<", "__irshift__": ">>"}
        if isinstance(f, A.Attribute) and f.attr in IOPS and len(e.args) == 1 and not e.kwargs and not ctx.in_spec \
                and self._is_place(f.value) and ((self.peek_type(f.value, ctx) or UNIT).is_int
                                                 or (self.peek_type(f.value, ctx) or UNIT).kind == "float"):
            # `x.__iadd__(1)` on a scalar: the in-place operator, `x += 1` (its value is None)
            lines = self.capture(lambda: self.stmt(A.AugAssign(sp, f.value, IOPS[f.attr], e.args[0]), ctx))
            ctx.pre.extend((ln.strip(), sp) for ln in lines)
            return "()", UNIT
        if isinstance(f, A.Attribute) and isinstance(f.value, A.Name) and f.value.id == "Self" \
                and isinstance(self.tenv.get(f.attr), FnRef) and not e.params:
            return self.call_fnref(self.tenv[f.attr], e, ctx)  # `Self.f(x)` of a function-valued struct parameter
        if isinstance(f, A.Name) and ctx.lookup(f.id) is None and isinstance(self.tenv.get(f.id), GenFnRef):
            # `F[4](x)` of a generic function bound to `F`: that function's instance
            return self.call(replace(e, func=A.Name(f.span, self.tenv[f.id].name)), ctx, want)
        if isinstance(f, A.Call) and isinstance(f.func, A.Name) and f.func.id == "type_of" and len(f.args) == 1 \
                and ctx.lookup("type_of") is None and not ctx.in_spec:
            tt_ = self.peek_type(f.args[0], ctx)
            if tt_ is None:
                raise err(sp, "type_of(...) of an expression whose type is not known here")
            return self.default_value(tt_, e, ctx)  # `type_of(x)()`: that type's default value
        if isinstance(f, A.Name) and ctx.lookup(f.id) is None and isinstance(self.tenv.get(f.id), RType) \
                and (self.tenv[f.id].is_int or self.tenv[f.id] == BOOL) and not e.args and not e.kwargs and not e.params:
            return self.default_value(self.tenv[f.id], e, ctx)  # `T()` of a type parameter bound to Int / Bool
        if self.fn_name_queries and isinstance(f, A.Name) and f.id in self.fn_name_queries:
            fq = self.fn_name_query(e, ctx)
            if fq is not None:
                return self.str_lit(fq, ctx)
        if isinstance(f, A.Lambda) and f.typed and not ctx.in_spec:
            return self.call_fnref(self.lambda_ref(f, ctx), replace(e, params=[]), ctx)  # `(lambda ...)(21)`
        if self.thin_fns and not ctx.in_spec and len(e.params) == 1 and isinstance(f, A.Name) \
                and ctx.lookup(f.id) is not None and ctx.lookup(f.id).type.kind == "list" \
                and ctx.lookup(f.id).type.args[0].kind == "thinfn":
            f = A.Subscript(f.span, f, list(e.params))  # `fs[0](1)`: an element of a List of function values
            e = replace(e, func=f, params=[])
        if self.thin_fns and not ctx.in_spec and not e.params:
            ft_ = self.peek_type(f, ctx) if not (isinstance(f, A.Name) and ctx.lookup(f.id) is None) else None
            if ft_ is not None and ft_.kind == "thinfn":
                fc_, _ = self.expr(f, ctx)
                return self.thin_call(fc_, ft_, e, ctx)  # a call of a function value
        if ((isinstance(f, A.Subscript) and isinstance(f.value, A.Name) and f.value.id in ("Pointer", "UnsafePointer"))
                or (isinstance(f, A.Name) and f.id in ("Pointer", "UnsafePointer") and e.params)) \
                and not e.args and [k for k, _ in e.kwargs] == ["unsafe_from_address"] and not ctx.in_spec:
            rt_ = self.resolve_type(self.type_from_expr(f) if isinstance(f, A.Subscript) else
                                    A.TypeRef(f.id, [self.type_from_expr(x) for x in e.params], sp))
            if rt_.kind != "raw":
                raise err(sp, "unsafe_from_address needs an untracked origin (`MutUntrackedOrigin`)")
            ac_, at_ = self.expr(e.kwargs[0][1], ctx, want=INT)
            if at_ != INT:
                raise err(sp, "an address is an Int")
            return f"m2v_raw_foreign({ac_})", rt_  # foreign memory: an access stops the run
        if isinstance(f, A.Attribute) and f.attr == "unsafe_bitcast" and len(e.params) == 1 and not e.args \
                and not e.kwargs and not ctx.in_spec and isinstance(f.value, A.Name):
            bv_ = ctx.lookup(f.value.id)
            tn_ = e.params[0]
            if bv_ is not None and bv_.conv == "ptralias" and isinstance(tn_, A.Name) and tn_.id == "NoneType":
                # an opaque (void) pointer to a place: only passed along (an access stops the run)
                self.raw_used = True
                return "m2v_raw_dangling()", RType("raw", "imm", (UNIT,))
        if self.memory_imported and not ctx.in_spec and (
                (isinstance(f, A.Name) and f.id == "Layout" and len(e.params) == 1 and not e.args
                 and [k for k, _ in e.kwargs] == ["count"])
                or (isinstance(f, A.Attribute) and f.attr == "single" and not e.args and not e.kwargs
                    and isinstance(f.value, A.Subscript) and isinstance(f.value.value, A.Name)
                    and f.value.value.id == "Layout" and len(f.value.index) == 1)):
            # a Layout value: its element count
            et_ = self.resolve_type(self.type_from_expr(e.params[0] if isinstance(f, A.Name) else f.value.index[0]))
            if isinstance(f, A.Attribute):
                return "1i64", RType("layout", "", (et_,))
            n_, nt_ = self.expr(e.kwargs[0][1], ctx, want=INT)
            if nt_ != INT:
                raise err(sp, "the count is Int")
            return n_, RType("layout", "", (et_,))
        if isinstance(f, A.Name) and f.id == "ThinAllocation" and self.memory_imported and not e.args \
                and [k for k, _ in e.kwargs] == ["unsafe_owned_ptr"] and not ctx.in_spec:
            code_, t_ = self.expr(e.kwargs[0][1], ctx)
            if t_.kind != "raw":
                raise err(sp, "ThinAllocation(unsafe_owned_ptr=p) of an untracked pointer")
            return code_, t_
        if self.ref_fns and not ctx.in_spec:
            pl = self.ref_call_of(e, ctx)
            if pl is not None:
                return self.expr(pl, ctx, want)  # a ref-returning call read as a value
        if isinstance(f, A.Name) and f.id == "m2v_opaque_stop" and len(e.args) == 1 and isinstance(e.args[0], A.StrLit):
            return f"mojo_opaque_unrun({json.dumps(e.args[0].value)})", UNIT
        if isinstance(f, A.Name) and f.id in ("m2v_clz", "m2v_ctz", "m2v_popc") and len(e.args) == 1:
            if ctx.in_spec:
                raise err(sp, "std.bit functions in a specification are not modeled")
            code, t = self.expr(e.args[0], ctx, want)
            if not t.is_int or t.int_info.bits > 64:
                raise err(sp, f"std.bit of {t} (integer scalars up to 64 bits are modeled)")
            return f"{f.id}_{t.int_info.rust}({code})", t
        if isinstance(f, A.Name) and f.id == "rebind" and len(e.params) == 1 and len(e.args) == 1 and not e.kwargs \
                and ctx.lookup("rebind") is None and "rebind" not in self.fns:
            # `rebind[T](x)`: a compile-time assertion that x's type is T; after monomorphization both are known
            tt = self.resolve_type(self.type_from_expr(e.params[0]))
            code, t = self.expr(e.args[0], ctx, want=tt)
            if t != tt:
                raise err(sp, f"rebind[{tt}] of a {t} (only a rebind to the value's own type is modeled)")
            return code, t
        if isinstance(f, A.Name) and f.id == "m2v_opaque_default" and not e.args and want is not None:
            return f"m2v_opaque_default::<{want.rust()}>()", want
        if isinstance(f, A.Name) and f.id == "materialize" and len(e.params) == 1 and not e.args and not e.kwargs \
                and ctx.lookup("materialize") is None and "materialize" not in self.fns \
                and "materialize" not in self.generic_fns and "materialize" not in self.unmodeled:
            # `materialize[v]()`: a runtime copy of the comptime value `v`
            return self.expr(e.params[0], ctx, want)
        if isinstance(f, A.Attribute) and f.attr in self.DTYPE_PREDICATES and not e.args and not e.kwargs \
                and not (isinstance(f.value, A.Name) and ctx.lookup(f.value.id) is not None):
            dt = self.dtype_value(f.value, ctx)
            if dt is not None:  # `dtype.is_floating_point()`: a compile-time Bool
                return ("true" if self.DTYPE_PREDICATES[f.attr](dt) else "false"), BOOL
        if isinstance(f, A.Attribute) and isinstance(f.value, A.Name) and f.value.id == "Codepoint" \
                and ctx.lookup("Codepoint") is None and f.attr == "ord":
            if len(e.args) != 1 or e.kwargs or not isinstance(e.args[0], A.StrLit) or len(e.args[0].value) != 1:
                raise err(sp, "Codepoint.ord() of a one-character string literal")
            cp = ord(e.args[0].value)
            return (f"{cp}int", SPECINT) if ctx.in_spec else (f"{cp}u32", CODEPOINT)
        if isinstance(f, A.Name) and f.id == "Codepoint" and ctx.lookup("Codepoint") is None \
                and "Codepoint" not in self.fns and "Codepoint" not in self.structs:
            # Codepoint(lit: StringLiteral) (one character), Codepoint(codepoint: UInt8) (cannot fail), and
            # Codepoint(unsafe_unchecked_codepoint=u) (Mojo does not check; here validity is an obligation)
            if len(e.args) == 1 and not e.kwargs and isinstance(e.args[0], A.StrLit):
                if len(e.args[0].value) != 1:
                    raise err(sp, "Codepoint(literal) of a string literal that is not one character")
                cp = ord(e.args[0].value)
                return (f"{cp}int", SPECINT) if ctx.in_spec else (f"{cp}u32", CODEPOINT)
            u8 = int_type("UInt8")
            if len(e.args) == 1 and not e.kwargs:
                c_, t_ = self.expr(e.args[0], ctx, want=u8)
                if t_ != u8 and not (t_.kind == "intlit" or isinstance(e.args[0], A.IntLit)):
                    raise err(sp, f"Codepoint({t_}): the initializer takes a UInt8")
                if isinstance(e.args[0], A.IntLit) and not 0 <= e.args[0].value <= 255:
                    raise err(sp, "Codepoint(n) takes a UInt8 (0..255)")
                return (f"({c_} as int)", SPECINT) if ctx.in_spec else (f"({c_} as u32)", CODEPOINT)
            if not e.args and len(e.kwargs) == 1 and e.kwargs[0][0] == "unsafe_unchecked_codepoint" and not ctx.in_spec:
                u32 = int_type("UInt32")
                c_, t_ = self.expr(e.kwargs[0][1], ctx, want=u32)
                if t_ != u32:
                    raise err(sp, f"Codepoint(unsafe_unchecked_codepoint={t_}): it takes a UInt32")
                v_ = ctx.fresh("cp")
                return (f"{{ let {v_}: u32 = {c_}; proof {{ assert({v_} <= 0x10FFFFu32 && !(0xD800u32 <= {v_} && "
                        f"{v_} <= 0xDFFFu32)); }} {v_} }}"), CODEPOINT
            raise err(sp, "Codepoint(...): a one-character literal, a UInt8, or unsafe_unchecked_codepoint=")
        if isinstance(f, A.Attribute) and f.attr in self.CODEPOINT_PREDS and not e.args and not e.kwargs:
            pt = self.peek_type(f.value, ctx)
            if pt is not None and (pt.kind == "codepoint" or (ctx.in_spec and self.static_type(f.value, ctx) == CODEPOINT)):
                # Codepoint predicates as their observed sets (Mojo 1.2; `is_posix_space` includes 0x1c..0x1e)
                code, _ = self.expr(f.value, ctx)
                v = code if ctx.in_spec else ctx.fresh("cp")
                lit = (lambda n: f"{n}int") if ctx.in_spec else (lambda n: f"{n}u32")
                kind, data = self.CODEPOINT_PREDS[f.attr]
                if kind == "range":
                    body = f"{lit(data[0])} <= {v} && {v} <= {lit(data[1])}"
                elif kind == "set":
                    body = " || ".join(f"{v} == {lit(n)}" for n in data)
                else:  # utf8_byte_length
                    body = (f"if {v} < {lit(128)} {{ {lit(1)[:-3] if not ctx.in_spec else 1} }} else if {v} < {lit(2048)} "
                            f"{{ 2 }} else if {v} < {lit(65536)} {{ 3 }} else {{ 4 }}")
                    body = body.replace("{ 1 }", "{ 1i64 }" if not ctx.in_spec else "{ 1int }")
                    body = body.replace("{ 2 }", "{ 2i64 }" if not ctx.in_spec else "{ 2int }").replace(
                        "{ 3 }", "{ 3i64 }" if not ctx.in_spec else "{ 3int }").replace("{ 4 }", "{ 4i64 }" if not ctx.in_spec else "{ 4int }")
                    body = body.replace(f"{{ {lit(1)[:-3]} }}", "{ 1i64 }")
                    rt = SPECINT if ctx.in_spec else INT
                    return (f"({body})" if ctx.in_spec else f"{{ let {v}: u32 = {code}; {body} }}"), rt
                return (f"({body})" if ctx.in_spec else f"{{ let {v}: u32 = {code}; {body} }}"), BOOL
        if isinstance(f, A.Attribute) and f.attr == "to_u32" and not e.args and not e.kwargs:
            pt = self.peek_type(f.value, ctx)
            if pt is not None and (pt.kind == "codepoint" or (ctx.in_spec and self.static_type(f.value, ctx) == CODEPOINT)):
                code, _ = self.expr(f.value, ctx)
                return (code, SPECINT) if ctx.in_spec else (code, int_type("UInt32"))
        if isinstance(f, A.Name) and f.id == "materialize" and ctx.lookup("materialize") is None \
                and len(e.params) == 1 and isinstance(e.params[0], A.Name) and not e.args and not e.kwargs:
            return self.expr(e.params[0], ctx, want)  # `materialize[C]()`: a run-time copy of a comptime value
        if isinstance(f, A.Name) and f.id == "List" and ctx.lookup("List") is None and "List" not in self.fns \
                and not e.params and len(e.args) == 1 and not e.kwargs and isinstance(e.args[0], A.Call) \
                and isinstance(e.args[0].func, A.Name) and e.args[0].func.id == "range" and ctx.lookup("range") is None:
            # `List(range(a, b))`: the Ints of the range, as `[i for i in range(a, b)]`
            return self.expr(A.ListComp(sp, A.Name(sp, "m2v_ci_lr"), "m2v_ci_lr", e.args[0], None), ctx, want)
        if isinstance(f, A.Name) and f.id == "Span" and ctx.lookup("Span") is None:
            if ctx.in_spec and len(e.args) == 1:
                return self.expr(e.args[0], ctx)  # a Span of x is x's elements
            raise err(sp, "Span(x) is a view: bind it to a variable or pass it to a Span argument")
        if isinstance(f, A.Name):
            name = f.id
            fr = None
            v = ctx.lookup(name)
            if v is not None and v.conv == "fnref":
                fr = v.fnref
            elif v is None and isinstance(self.tenv.get(name), FnRef):
                fr = self.tenv[name]  # type: ignore[assignment]
            if fr is None and v is not None and v.conv == "genfn":
                fr, e = self.instantiate_nested(v, e, ctx)  # `double[Int](5)` of a generic nested def
                e = replace(e, params=[])
            if fr is not None:
                if e.params:
                    raise err(sp, "compile-time parameters on a function value")
                return self.call_fnref(fr, e, ctx)
            if name in ("bit_width_of",) + tuple(self.TARGET_QUERIES) and v is None and name in self.sys_layout_names \
                    and name not in self.fns:
                cv_ = self.const_eval(e)  # a compile-time Int or Bool (`bit_width_of[Int64]()`, `is_64bit()`)
                if isinstance(cv_, bool):
                    return ("true" if cv_ else "false"), BOOL
                return self.int_lit(cv_, want if want is not None and want.is_int else None, ctx, sp)
            if name == "comptime" and v is None and len(e.args) == 1 and not e.kwargs and name not in self.fns:
                # `x * comptime (len(primes))`: the value computed at compile time
                try:
                    cv_ = self.const_eval(e.args[0])
                except TranslateError:
                    if not (self.effect_free_call(e.args[0], ctx) or self._effect_free(e.args[0])):
                        raise
                    # `comptime (f())` of a function with no effects, or `comptime (names[i])` of a pure value: the
                    # value is the same computed at run time
                    a0 = e.args[0]
                    if isinstance(a0, A.Subscript) and isinstance(a0.value, A.Name) and len(a0.index) == 1 \
                            and a0.kw is None and ctx.lookup(a0.value.id) is None \
                            and isinstance(ctx.cval(a0.value.id), LocalExprConst):
                        lit = self.expr_consts[ctx.cval(a0.value.id).key][1]  # type: ignore[union-attr]
                        if isinstance(lit, A.ListLit):
                            k = self.const_eval(a0.index[0])
                            if isinstance(k, bool) or not 0 <= k < len(lit.elts):
                                raise err(a0.span, f"comptime index {k} out of range")
                            return self.expr(lit.elts[k], ctx, want)  # the element itself
                    return self.expr(a0, ctx, want)
                if isinstance(cv_, bool):
                    return ("true" if cv_ else "false"), BOOL
                return self.int_lit(cv_, want if want is not None and want.is_int else None, ctx, sp)
            if name in self.param_aliases and v is None and e.params:
                # `TwoOfAKind[.float32](1.0, 2.0)`: the call of the type the alias names
                ex = self.expand_param_alias(name, list(e.params), sp)
                if isinstance(ex, A.Subscript) and isinstance(ex.value, A.Name):
                    return self.call(replace(e, func=ex.value, params=list(ex.index)), ctx, want)
                if isinstance(ex, A.Name):
                    return self.call(replace(e, func=ex, params=[]), ctx, want)
                raise err(sp, f"`{name}[...]` is not a type to construct")
            if name in ("hex", "bin", "oct") and v is None and not user_defined(self.fns, name) and len(e.args) == 1 \
                    and not ctx.in_spec and all(k == "prefix" for k, _ in e.kwargs) \
                    and (lambda t: t is not None and (t == BOOL or t.is_int and t.int_info.rust != "u128"))(
                        self.peek_type(e.args[0], ctx)):
                hc_, ht_ = self.expr(e.args[0], ctx)
                if ht_ == BOOL:
                    hc_, ht_ = f"(if {hc_} {{ 1i64 }} else {{ 0i64 }})", INT
                if not ht_.is_int or ht_.int_info.rust == "u128":
                    raise err(sp, f"{name}() of {ht_} (integer scalars up to 64 bits and Bool are modeled)")
                kw = dict(e.kwargs)
                if "prefix" in kw:
                    pc_, pt_ = self.expr(kw["prefix"], ctx)
                    if pt_.kind != "string":
                        raise err(sp, f"{name}(prefix={pt_})")
                    pre_ = pc_ if pc_.startswith("&") else f"&{pc_}"
                else:
                    pre_ = "&" + self.str_lit({"hex": "0x", "bin": "0b", "oct": "0o"}[name], ctx)[0]
                radix = {"hex": 16, "bin": 2, "oct": 8}[name]
                return f"m2v_radix(({hc_}) as i128, {radix}u32, {pre_})", STRING  # (opaque to proofs)
            if name == "chr" and v is None and not user_defined(self.fns, "chr") and len(e.args) == 1 and not e.kwargs \
                    and not ctx.in_spec and self.peek_type(e.args[0], ctx) == INT:
                cc_, ct_ = self.expr(e.args[0], ctx, want=INT)
                if ct_ != INT:
                    raise err(sp, f"chr({ct_}) (it takes an Int)")
                return f"m2v_chr({cc_})", STRING
            if name in self.generic_fns and v is None:
                if name in self.fns and not e.params:
                    # overloads with and without compile-time parameters: Mojo prefers an applicable one without
                    # (observed, Mojo 1.2: `f(x: Int)` wins over `f[T: Intable](x: T)` for `f(1)`)
                    try:
                        plain = self.pick(self.fns[name], e.args, e.kwargs, ctx, sp)
                        if not self.trial_args(plain, self.bind_args(plain, e.args, e.kwargs, sp), ctx):
                            plain = None  # (`pick` does not check a single candidate)
                    except TranslateError:
                        plain = None
                    if plain is not None:
                        return self.user_call(plain, e.args, e.kwargs, ctx, sp)
                return self.generic_call(name, e, ctx)
            if name in self.generic_structs and v is None:
                d = self.generic_structs[name]
                pos = [self.type_from_expr(p) for p in e.params if not isinstance(p, A.KwArg)]
                kws = {p.name: self.type_from_expr(p.value) for p in e.params if isinstance(p, A.KwArg)}
                given = {mp.name for mp in d.metaparams[:len(pos)]} | set(kws)
                missing = [mp for mp in d.metaparams if mp.name not in given and mp.default is None]
                pre = self.infer_struct_params(d, missing, e, ctx) if missing else None
                inst = self.instantiate_struct(name, pos, sp, kws, pre)
                return self.construct(self.structs[inst], replace(e, params=[]), ctx)
            if v is None and ((name == "Variant" and e.params) or (name in self.type_aliases and not e.params)):
                t = self.resolve_type(A.TypeRef(name, [self.type_from_expr(p) for p in e.params], sp))
                if t.kind == "struct":
                    return self.construct(self.structs[t.name], e, ctx)
                if t.kind == "simd":
                    return self.simd_ctor(t, e, ctx)
                if t.is_int:
                    return self.cast(t.name, replace(e, params=[]), ctx)
                if t.kind != "variant" or len(e.args) != 1 or e.kwargs:
                    raise err(sp, f"constructing {t}: pass one member value")
                return self.expr(e.args[0], ctx, want=t, consume=True)
            if e.params and name in ("SIMD", "Scalar") and v is None:
                t = self.resolve_type(A.TypeRef(name, [self.type_from_expr(p) for p in e.params], sp))
                if t.kind != "simd":
                    if t == BOOL:
                        raise err(sp, "SIMD[DType.bool, 1](...) (use Bool)")
                    if t.kind == "float":
                        return self.expr(A.Call(sp, A.Name(sp, t.name), e.args, e.kwargs), ctx, want)  # `Float64(...)`
                    return self.cast(t.name, replace(e, params=[]), ctx)
                return self.simd_ctor(t, e, ctx)
            if e.params and name == "Set" and v is None and ctx.in_spec and not e.args and not e.kwargs \
                    and len(e.params) == 1:
                et = self.resolve_type(self.type_from_expr(e.params[0]), spec_fn=True)
                et = SPECINT if et.is_int else et
                return f"Set::<{et.rust()}>::empty()", RType("sset", "", (et,))  # a mathematical set
            if e.params and name in ("Dict", "Set") and v is None:
                t = self.resolve_type(A.TypeRef(name, [self.type_from_expr(p) for p in e.params], sp))
                if e.args or e.kwargs:
                    raise err(sp, f"{name}[...]() takes no arguments")
                if ctx.in_spec:
                    if name == "Dict":
                        kt, vt = t.args
                        mk = SPECINT if kt.is_integral and kt != STRING else (SSTR if kt == STRING else kt)
                        mv = SPECINT if vt.is_integral else vt
                        return f"Map::<{mk.rust()}, {mv.rust()}>::empty()", RType("map", "", (mk, mv))
                    raise err(sp, f"constructing a {name} in a spec")
                return f"{t.rust().split('<')[0]}::new()", t
            if e.params and v is None and name == "List" and len(e.args) == 1 and not e.kwargs and not ctx.in_spec:
                t = self.resolve_type(A.TypeRef(name, [self.type_from_expr(p) for p in e.params], sp))
                code, at = self.expr(e.args[0], ctx)
                if at != t or not self.is_copy_type(t.args[0]):
                    raise err(sp, f"{t}({at}): only a copy of a list of trivially copyable elements is modeled")
                return f"mojo_vec_copy(&{code})", t  # `List[T](xs)` / `List[UInt8](s.as_bytes())`: a copy
            if e.params and v is None and name == "List" and not e.args and not e.kwargs:
                t = self.resolve_type(A.TypeRef(name, [self.type_from_expr(p) for p in e.params], sp))
                if ctx.in_spec:
                    return f"Seq::<{t.args[0].rust()}>::empty()", seq_of(t.args[0])
                return "Vec::new()", t  # `List[T]()`: empty
            if e.params and v is None and name in ("Array", "InlineArray") and e.args and not e.kwargs:
                t = self.resolve_type(A.TypeRef(name, [self.type_from_expr(p) for p in e.params], sp))
                if t.kind == "array" and len(e.args) == int(t.name):
                    # `InlineArray[T, N](v1, ..., vN)` (and StaticTuple): the elements in order, as the literal
                    return self.expr(A.ListLit(sp, list(e.args)), ctx, want=t)
            if e.params and v is None and name in ("Array", "InlineArray", "List") and not e.args \
                    and len(e.kwargs) == 1:
                t = self.resolve_type(A.TypeRef(name, [self.type_from_expr(p) for p in e.params], sp))
                kw, val = e.kwargs[0]
                if t.kind == "array" and kw == "fill":
                    # `Array[T, N](fill=v)`: every element is v (Rust's `[v; N]`)
                    et = t.args[0]
                    if not self.is_copy_type(et):
                        raise err(sp, "Array(fill=...) of non-trivial elements")
                    if et.kind == "float" and isinstance(val, A.IntLit) and not ctx.in_spec:
                        code, vt = self.float_lit(A.FloatLit(val.span, str(val.value)), et, ctx)
                    else:
                        code, vt = self.expr(val, ctx, want=et)
                    if ctx.in_spec:
                        if et.is_int:
                            code = self.spec_coerce(val, ctx, et)
                        return f"Seq::new({t.name}nat, |m2v_i: int| {code})", seq_of(et)
                    if vt != et:
                        raise err(sp, f"fill value {vt} for {t}")
                    tmp = ctx.fresh("fill")
                    ctx.pre.append((f"let {tmp}: {et.rust()} = {code};", sp))
                    ctx.pre.append((f"let {tmp}_a: {t.rust()} = [{tmp}; {t.name}];", sp))
                    ctx.pre.append((f"proof {{ assert(forall|m2v_i: int| 0 <= m2v_i < {t.name} ==> "
                                    f"#[trigger] {tmp}_a@[m2v_i] == {tmp}); }}", sp))
                    return f"{tmp}_a", t
                if t.kind == "list" and kw == "capacity" and not ctx.in_spec:
                    cc, ct = self.expr(val, ctx, want=INT)
                    if ct != INT:
                        raise err(sp, "List(capacity=...) takes an Int")
                    return f"{{ let _ = {cc}; Vec::new() }}", t  # capacity is not observable: an empty list
            if e.params and v is None and name == "List" and not e.args and sorted(k for k, _ in e.kwargs) == ["fill", "length"] \
                    and not ctx.in_spec:
                t = self.resolve_type(A.TypeRef(name, [self.type_from_expr(p) for p in e.params], sp))
                kw = dict(e.kwargs)
                if not self.is_copy_type(t.args[0]):
                    raise err(sp, f"{t}(length=, fill=) of non-trivial elements")
                n, nt = self.expr(kw["length"], ctx, want=INT)
                fv, ft = self.expr(kw["fill"], ctx, want=t.args[0])
                if nt != INT or ft != t.args[0]:
                    raise err(sp, f"{t}(length=Int, fill={t.args[0]})")
                return f"mojo_vec_fill({n}, {fv})", t
            if name in ("size_of", "align_of", "simd_width_of") and v is None and len(e.params) == 2 \
                    and self.is_host_target(e.params[1], ctx):
                e = replace(e, params=e.params[:1])  # `size_of[T, CompilationTarget.current()]()`: the host's
            if name == "simd_width_of" and v is None and len(e.params) == 1 and not e.args and not e.kwargs \
                    and name in self.sys_layout_names and name not in self.fns and not ctx.in_spec:
                eb = self.layout(self.dtype(self.type_from_expr(e.params[0])), sp)[0]
                return f"m2v_simd_width({eb}i64)", INT  # the host's vector width (opaque to proofs)
            if name in ("size_of", "align_of") and v is None and len(e.params) == 1 and not e.args and not e.kwargs \
                    and name in self.sys_layout_names and name not in self.fns:
                size, align = self.layout(self.resolve_type(self.type_from_expr(e.params[0])), sp)
                return self.int_lit(size if name == "size_of" else align, want if want is not None and want.is_int
                                    else None, ctx, sp)
            if name == "ArcPointer" and v is None and self.arc_imported and "ArcPointer" not in self.fns \
                    and len(e.args) == 1 and not e.kwargs and len(e.params) <= 1:
                return self.arc_new(e, ctx)
            if e.params and name == "OwnedPointer" and v is None and len(e.params) == 1 and len(e.args) == 1 \
                    and not e.kwargs and "OwnedPointer" not in self.fns and self.owned_imported:
                pt = self.resolve_type(self.type_from_expr(e.params[0]))
                code, at = self.expr(e.args[0], ctx, want=pt, consume=True)
                if at != pt:
                    raise err(sp, f"OwnedPointer[{pt}]({at})")
                return code, pt  # `OwnedPointer[T](v)`: v, moved in
            if e.params and name == "alloc" and v is None and self.memory_imported and len(e.params) == 1 \
                    and "alloc" not in self.fns:
                # `alloc[T]({count = n})`: an Allocation, as `alloc(Layout[T](count=n))`. (The deprecated
                # `alloc[T](count=n)` returns a bare pointer, not an Allocation: not modeled.)
                cnt = None
                if len(e.args) == 1 and not e.kwargs and isinstance(e.args[0], A.InitList) \
                        and not e.args[0].args and [k for k, _ in e.args[0].kwargs] == ["count"]:
                    cnt = e.args[0].kwargs[0][1]
                if cnt is None:
                    raise err(sp, "alloc[T]({count = n}) (the deprecated pointer form and alignment parameters are not modeled)")
                lay = A.Call(sp, A.Name(sp, "Layout"), [], [("count", cnt)], list(e.params))
                return self.memory_call(name, replace(e, args=[lay], kwargs=[], params=[]), ctx)
            if name == "m2v_comptime_where" and v is None and len(e.args) == 2:
                # an instance of a parametric comptime with a `where` condition: the condition is checked now
                if not self.const_eval(e.args[0]):
                    raise err(sp, "a comptime declaration's `where` condition does not hold (Mojo rejects it)")
                return self.expr(e.args[1], ctx, want)
            if e.params:
                if name == "Optional" and len(e.params) == 1:
                    return self.optional_ctor(e, ctx)
                if name == "Tuple" and v is None and "Tuple" not in self.structs and not e.kwargs:
                    # `Tuple[Int, String](1, "x")`: the tuple of the arguments, with the given element types
                    tt = self.resolve_type(A.TypeRef("Tuple", [self.type_from_expr(p) for p in e.params], sp))
                    return self.expr(A.TupleLit(sp, list(e.args)), ctx, want=tt)
                if name in self.BIT_EXACT and name in self.bit_names and v is None:
                    return self.bit_exact(e, ctx, want)
                raise err(sp, f"`{name}` has no compile-time parameters")
            if ctx.in_spec:
                spec = self.spec_builtin(e, ctx)
                if spec is not None:
                    return spec
            if name == "loop_iter" and ctx.in_spec and not e.args:
                for fr in reversed(ctx.loop_stack):
                    if getattr(fr, "iter_var", None):
                        v = ctx.lookup(fr.iter_var)  # type: ignore[attr-defined]
                        assert v is not None
                        return fr.iter_var, v.type  # type: ignore[attr-defined]
                raise err(sp, "loop_iter() outside a `for x in iterable` loop")
            if name == "loop_index" and ctx.in_spec:
                for fr in reversed(ctx.loop_stack):
                    if fr.index_var:
                        return f"({fr.index_var} as int)", SPECINT
                raise err(sp, "loop_index() outside a `for x in xs` loop")
            if name in self.fns:
                return self.user_call(self.pick(self.fns[name], e.args, e.kwargs, ctx, sp), e.args, e.kwargs, ctx, sp)
            if name in self.tokens and v is None and not ctx.in_spec:
                # a new token stored in a field (`self.gs = GhostState()`): the field holds `Tracked<T>`
                return f"Tracked({self.token_new(e, ctx)})", RType("token", name)
            if name == "Self" and self.cur_struct:
                name = self.cur_struct
            if name in self.structs:
                return self.construct(self.structs[name], e, ctx)
            if name in ("len", "abs", "min", "max") or (name in ("any", "all") and v is None):
                return self.builtin(e, ctx, want)
            if name == "atol" and v is None:
                return self.atol(e, ctx)
            if name == "Optional" and v is None and not e.params and len(e.args) == 1 and not e.kwargs \
                    and not isinstance(e.args[0], A.NoneLit) and "Optional" not in self.fns:
                # `Optional(x)`: the payload type is x's (or the expected Optional's)
                pt = want.args[0] if want is not None and want.kind == "optional" else None
                code, at = self.expr(e.args[0], ctx, want=pt, consume=True)
                if ctx.in_spec:
                    raise err(sp, "Optional(x) in a specification (write Optional[T](x))")
                return f"Some({code})", optional_of(at)
            if name == "OwnedPointer" and v is None and len(e.args) == 1 and not e.kwargs and "OwnedPointer" not in self.fns:
                pt = self.resolve_type(self.type_from_expr(e.params[0])) if len(e.params) == 1 else None
                return self.expr(e.args[0], ctx, want=pt or want, consume=True)  # `OwnedPointer(v)`: v, moved in
            if name == "conforms_to" and v is None and not e.kwargs:
                return ("true" if self._where(e) else "false"), BOOL  # a compile-time Bool
            if name in self.bit_names and v is None:
                return self.bit_call(e, ctx, want)
            if name in INT_TYPES:
                return self.cast(name, e, ctx)
            if name in ("String", "StringSlice") and v is None:
                return self.string_ctor(e, ctx)
            if name in ("Float64", "Float32") and v is None:
                ft = RType("float", name)
                if ctx.in_spec or len(e.args) != 1 or e.kwargs:
                    raise err(sp, f"{name}(x) takes one value (and floats have no specification)")
                a0 = e.args[0]
                if isinstance(a0, (A.IntLit, A.FloatLit)):
                    return self.float_lit(A.FloatLit(a0.span, str(a0.value) if isinstance(a0, A.IntLit) else a0.text), ft, ctx)
                pf = self.peek_type(a0, ctx)
                if pf is not None and pf.kind == "struct" and pf.name in self.structs \
                        and "__float__" in self.structs[pf.name].methods:
                    a0 = A.Call(a0.span, A.Attribute(a0.span, a0, "__float__"), [])  # Floatable
                c, t = self.expr(a0, ctx)
                if t == STRING and name == "Float64":
                    # `Float64(s)` is `atof(s)`: raises on bad input; opaque (`mstr_atof`)
                    return self.raising_call(f"mstr_atof(&{c})", PreludeRaise("atof", ERROR), ctx, sp), ft
                if t == BOOL:
                    return f"(if {c} {{ 1.0{ft.rust()} }} else {{ 0.0{ft.rust()} }})", ft  # 1.0 / 0.0 (observed)
                if not (t.is_int or t.kind == "float"):
                    raise err(sp, f"{name}({t})")
                return f"({c} as {ft.rust()})", ft
            if name in ("alloc", "dealloc") and v is None and self.memory_imported:
                return self.memory_call(name, e, ctx)
            if name in ("create_task", "TaskGroup") and v is None and name in self.runtime_names:
                if not ctx.allow_coro:
                    raise err(sp, f"bind `{name}(...)` with `var` (it must be joined in the same block)")
                return self.task_api(name, e, ctx)
            if name == "_run" and v is None and "_run" in self.runtime_names:
                # private std.runtime._asyncrt._run: run a coroutine to completion from sync code
                if len(e.args) != 1 or e.kwargs:
                    raise err(sp, "_run(coroutine) takes one coroutine")
                a = e.args[0].value if isinstance(e.args[0], A.Transfer) else e.args[0]
                if isinstance(a, A.Name):
                    return self.join(a, ctx, sp, "_run")
                if not isinstance(a, A.Call):
                    raise err(sp, "_run of an expression")
                ctx.await_call = a.span
                try:
                    code, t = self.expr(a, ctx)
                finally:
                    left = ctx.await_call
                    ctx.await_call = None
                if left is not None:
                    raise err(sp, "_run of something that is not a coroutine")
                return code, t
            if name == "Bool" and not e.args and not e.kwargs:
                return "false", BOOL  # `Bool()` is False
            if name == "ord" and v is None and len(e.args) == 1 and not e.kwargs and isinstance(e.args[0], A.StrLit) \
                    and len(e.args[0].value) == 1:
                # `ord("c")`: the code point of a one-character literal
                return self.int_lit(ord(e.args[0].value), want if want is not None and want.is_int else None, ctx, sp)
            if name == "Bool":
                if len(e.args) != 1:
                    raise err(sp, "Bool() takes one argument")
                return self.cond(e.args[0], ctx), BOOL
            if name == "Error":
                return self.error_value(e, ctx)
            if ctx.in_spec and name in self.PRELUDE_SPECS and v is None and name not in self.fns and not e.kwargs:
                # a specification function the prelude defines (the meaning a proved prelude lemma is stated in)
                kinds, ret = self.PRELUDE_SPECS[name]
                if len(e.args) != len(kinds):
                    raise err(sp, f"`{name}` takes {len(kinds)} arguments")
                argc = [self.prelude_arg(a, k, name, ctx, sp) for a, k in zip(e.args, kinds)]
                return f"{name}({', '.join(argc)})", (BOOL if ret == "bool" else SPECINT)
            raise self.unknown_name(sp, "function", name)
        if isinstance(f, A.Attribute) and f.attr in ("requires", "ensures") and isinstance(f.value, A.Name) and ctx.in_spec:
            fr = None
            v = ctx.lookup(f.value.id)
            if v is not None and v.conv == "fnref":
                fr = v.fnref
            elif isinstance(self.tenv.get(f.value.id), FnRef):
                fr = self.tenv[f.value.id]  # type: ignore[assignment]
            if fr is not None:
                return self.requires_of(fr, e, ctx) if f.attr == "requires" else self.ensures_of(fr, e, ctx)
        if isinstance(f, A.Attribute) and f.attr == "count" and not e.args and isinstance(f.value, A.Call) \
                and isinstance(f.value.func, A.Attribute) and f.value.func.attr == "layout" and not f.value.args:
            rc, rt = self.expr(f.value.func.value, ctx)
            if rt.kind == "region":
                return (f"({rc}@.len() as int)", SPECINT) if ctx.in_spec else (f"{rc}.count()", INT)
        if isinstance(f, A.Attribute) and f.attr == "unsafe_ptr" and not e.args and not e.kwargs and not ctx.in_spec \
                and (self.peek_type(f.value, ctx) or UNIT) == STRING:
            # an untracked copy of the bytes: its origin is mutable, but writes are rejected (`mutro`)
            self.raw_used = True
            sc_, _ = self.expr(f.value, ctx)
            return f"m2v_raw_bytes(&{sc_}, {self.heap(BYTE, True, ctx)})", RType("raw", "mutro", (BYTE,))
        if isinstance(f, A.Attribute) and self.raw_hooks and not ctx.in_spec:
            if self.is_raw_deref(f.value, ctx):
                return self.raw_method_call(f, e, ctx, want)  # `p[].m(...)`
            rv0 = f.value.value if isinstance(f.value, A.Transfer) else f.value
            pt_ = self.peek_type(rv0, ctx)
            if pt_ is not None and pt_.kind == "raw":
                return self.raw_method(f, e, pt_, ctx)
            if pt_ is not None and pt_.kind == "region" and f.attr in ("unsafe_leak", "into_thin") and not e.args:
                code_, _ = self.expr(rv0, ctx)
                return self.raw_adopt(e, code_, pt_, ctx), self.raw_of(pt_.args[0])
            if f.attr == "unsafe_dangling" and not e.args and isinstance(f.value, A.Subscript) \
                    and isinstance(f.value.value, A.Name) and f.value.value.id in ("Pointer", "UnsafePointer"):
                rt_ = self.resolve_type(self.type_from_expr(f.value))
                if rt_.kind == "raw":
                    return "m2v_raw_dangling()", rt_
        if isinstance(f, A.Attribute) and f.attr in ("unsafe_ptr", "unsafe_offset", "unsafe_write", "unsafe_load",
                                                    "unsafe_store", "unsafe_strided_load", "unsafe_strided_store", "init_pointee_move", "init_pointee_copy",
                                                    "unsafe_deinit_pointee", "destroy_pointee"):
            pt0 = self.peek_type(f.value, ctx)
            if pt0 is not None and pt0.kind == "region" and f.attr == "unsafe_ptr" and not e.args:
                key = f.value.id if isinstance(f.value, A.Name) else None
                if key is None:
                    raise err(sp, "unsafe_ptr() of an allocation variable")
                if key in ctx.freed:
                    raise err(sp, f"`{key}` was deallocated")
                return ("0int" if ctx.in_spec else "0i64"), self.ptr_of(pt0.args[0], True, key)
            if pt0 is not None and pt0.kind == "ptr":
                return self.ptr_method(f, e, ctx)
        if isinstance(f, A.Attribute) and isinstance(f.value, A.Name) and not ctx.in_spec:
            tv = ctx.lookup(f.value.id)
            if tv is not None and tv.conv == "taskgroup":
                return self.taskgroup_method(f, tv, e, ctx)
            if tv is not None and tv.conv == "task":
                if f.attr != "wait" or e.args or e.kwargs:
                    raise err(sp, f"Task.{f.attr} is not modeled (use wait() or await)")
                return self.join(f.value, ctx, sp, "wait")
        if isinstance(f, A.Attribute) and f.attr == "wait" and not e.args and isinstance(f.value, A.Call) \
                and isinstance(f.value.func, A.Name) and f.value.func.id == "create_task" \
                and "create_task" in self.runtime_names and ctx.lookup("create_task") is None:
            # `create_task(f(x)).wait()`: created and joined at once
            inner = f.value.args[0] if len(f.value.args) == 1 else None
            if inner is None or not isinstance(inner, A.Call):
                raise err(sp, "create_task(f(...)).wait() needs a call")
            ctx.await_call = inner.span
            try:
                code, t = self.expr(inner, ctx)
            finally:
                left = ctx.await_call
                ctx.await_call = None
            if left is not None:
                raise err(sp, "create_task of something that is not a coroutine")
            return code, t
        if isinstance(f, A.Attribute):
            if e.params and f.attr == "cast" and len(e.params) == 1 and not e.args and not e.kwargs:
                # `x.cast[dt]()`: the same value as the conversion `Scalar[dt](x)` / `SIMD[dt, w](x)` (observed,
                # Mojo 1.2.0: both truncate; to `bool`, non-zero is True)
                pt = self.peek_type(f.value, ctx)
                if pt is not None and (pt.is_int or pt == BOOL or pt.kind == "simd"):
                    ps = [self.type_from_expr(e.params[0])]
                    if pt.kind == "simd":
                        ps.append(self.type_from_expr(A.IntLit(sp, int(pt.name))))
                    t = self.resolve_type(A.TypeRef("SIMD" if pt.kind == "simd" else "Scalar", ps, sp))
                    conv = A.Call(sp, A.Name(sp, "Bool" if t == BOOL else "Int"), [f.value])
                    if t.kind == "simd" and pt.kind == "simd" and "float" in (pt.args[0].kind, t.args[0].kind):
                        vcode, _ = self.expr(f.value, ctx)
                        return self.simd_convert(vcode, pt, t, sp), t
                    if t.kind == "simd":
                        if not isinstance(f.value, A.Name):
                            raise err(sp, "SIMD .cast[...]() of an expression (bind it to a variable first)")
                        et = t.args[0]
                        lanes: list[A.Expr] = []
                        for k in range(int(t.name)):
                            lane = A.Subscript(sp, f.value, [A.IntLit(sp, k)])
                            lanes.append(A.Compare(sp, lane, ["!="], [A.IntLit(sp, 0)]) if et == BOOL and pt.args[0] != BOOL
                                         else A.Call(sp, A.Name(sp, et.name), [lane]) if et.is_int else lane)
                        return self.simd_ctor(t, A.Call(sp, A.Name(sp, "SIMD"), lanes), ctx)
                    if t == BOOL:
                        return self.expr(A.Compare(sp, f.value, ["!="], [A.IntLit(sp, 0)]), ctx, want) \
                            if pt != BOOL else self.expr(f.value, ctx, want)
                    if t.is_int:
                        return self.cast(t.name, conv, ctx)
                    if t.kind == "float" and pt.is_int:
                        return self.expr(A.Call(sp, A.Name(sp, t.name), [f.value]), ctx, want)  # `Float64(x)`
            if f.attr == "slice" and not e.args and not e.kwargs and e.params and not ctx.in_spec:
                st_ = self.peek_type(f.value, ctx)
                if st_ is not None and st_.kind == "simd":
                    # `v.slice[n, offset=k]()`: lanes k .. k+n-1, a new vector
                    pos = [p for p in e.params if not isinstance(p, A.KwArg)]
                    kw = {p.name: p.value for p in e.params if isinstance(p, A.KwArg)}
                    if len(pos) != 1 or set(kw) - {"offset"}:
                        raise err(sp, "SIMD.slice[width, offset=k]()")
                    n, k = self.const_eval(pos[0]), self.const_eval(kw.get("offset", A.IntLit(sp, 0)))
                    if not (isinstance(n, int) and isinstance(k, int)) or n < 1 or k < 0 or k + n > int(st_.name):
                        raise err(sp, f"SIMD.slice[{n}, offset={k}] of a {st_.name}-lane vector")
                    (v,) = self.hoist_operands([f.value], ctx, sp)
                    lanes = [A.Subscript(sp, v, [A.IntLit(sp, k + i)]) for i in range(n)]
                    dt = A.Attribute(sp, A.Name(sp, "DType"), self.REFLECT_DTYPES.get(st_.args[0].name)
                                     or st_.args[0].name.lower())
                    ctor = A.Call(sp, A.Name(sp, "SIMD"), lanes, [], params=[dt, A.IntLit(sp, n)])
                    return self.expr(ctor, ctx)
            if e.params and f.attr == "cast" and len(e.params) == 1 and not e.args and not e.kwargs:
                st0 = self.peek_type(f.value, ctx)
                if st0 is not None and (st0.is_int or st0.kind == "float" or st0 == BOOL):
                    # `x.cast[.int32]()` of a scalar: the conversion to that scalar type
                    tt = self.dtype(self.type_from_expr(e.params[0]))
                    nm = "Bool" if tt == BOOL else tt.name
                    return self.expr(A.Call(sp, A.Name(sp, nm), [f.value]), ctx, want)
            if e.params:
                recv, rt = self.expr(f.value, ctx)
                if rt.kind == "variant":
                    return self.variant_method(f, recv, rt, e, ctx)
                if rt.kind == "simd":
                    return self.simd_method(f, recv, rt, e, ctx)
                if rt.kind == "struct" and f.attr in self.structs[rt.name].generic_methods:
                    return self.generic_method_call(self.structs[rt.name], f.attr, f.value, e, ctx)
                raise err(sp, "compile-time parameters in calls")
            if isinstance(f.value, A.Name) and ctx.lookup(f.value.id) is None:
                mt = self.member_of(f.value.id, f.attr)
                if isinstance(mt, RType):
                    return self.default_value(mt, e, ctx)  # `T.Unit()`
            tinfo = self.type_struct(f.value.id) if isinstance(f.value, A.Name) and ctx.lookup(f.value.id) is None \
                else None
            if tinfo is None and isinstance(f.value, A.Subscript) and isinstance(f.value.value, A.Name) \
                    and f.value.value.id in self.generic_structs and ctx.lookup(f.value.value.id) is None:
                st = self.resolve_type(self.type_from_expr(f.value))  # `Generic[T].static_method(...)`
                if st.kind == "struct":
                    tinfo = self.structs[st.name]
            if tinfo is None and isinstance(f.value, A.Name) and f.value.id in self.generic_structs \
                    and ctx.lookup(f.value.id) is None:
                # `Two.fire(One(1), One(2))`: the struct's parameters are inferred from the static method's arguments
                gd = self.generic_structs[f.value.id]
                statics = [[p for p in m.params] for m in gd.methods if m.name == f.attr and m.is_static]
                missing = [mp for mp in gd.metaparams if mp.default is None]
                pre = self.infer_struct_params(gd, missing, e, ctx, statics) if statics else None
                if pre is not None:
                    tinfo = self.structs[self.instantiate_struct(f.value.id, [], sp, None, pre)]
            if tinfo is not None and f.attr == "__init__":
                return self.construct(tinfo, replace(e, func=A.Name(sp, tinfo.name), params=[]), ctx)  # `T.__init__(...)`
            if tinfo is not None:
                info = tinfo
                sname = info.name
                if f.attr in info.generic_methods:
                    return self.generic_method_call(info, f.attr, None, e, ctx)
                cands = [g for g in info.methods.get(f.attr, []) if not g.params or g.params[0].name != "self"]
                if not cands:
                    raise err(sp, f"`{sname}` has no static method `{f.attr}`")
                return self.user_call(self.pick(cands, e.args, e.kwargs, ctx, sp), e.args, e.kwargs, ctx, sp)
            if self.token_var(f.value, ctx) is not None:
                return self.token_method_call(f, e, ctx)
            if self.m2v_imported and not ctx.in_spec and (self.ghost_type(f.value, ctx) or UNIT).kind == "tmap":
                return self.tmap_op(f, e, ctx)
            pcv = f.value.value if isinstance(f.value, A.Transfer) else f.value
            if isinstance(pcv, A.Name) and (ctx.lookup(pcv.id) or Var("", UNIT)).type.kind == "pcell":
                return self.pcell_method(f, e, ctx)
            if self.m2v_imported and not isinstance(f.value, A.Transfer) \
                    and (self.peek_type(f.value, ctx) or UNIT).kind == "pptr":
                return self.pptr_method(f, e, ctx)
            if self.m2v_imported and not isinstance(f.value, A.Transfer) \
                    and (self.peek_type(f.value, ctx) or UNIT).kind == "patomic":
                return self.patomic_method(f, e, ctx)
            if self.is_span_expr(f.value, ctx):
                if not ctx.in_spec:
                    return self.span_method(f, e, ctx)
                if f.attr == "unsafe_get" and len(e.args) == 1:
                    return self.expr(A.Subscript(sp, f.value, [e.args[0]]), ctx)
            if f.attr == "format" and isinstance(f.value, A.StrLit) and not e.kwargs and not ctx.in_spec:
                return self.format_call(f.value, e, ctx)  # `"{0} {1}".format(a, b)`
            if f.attr == "base_name" and not e.args and not e.kwargs and isinstance(f.value, A.Subscript) \
                    and isinstance(f.value.value, A.Name) and f.value.value.id == "reflect" and len(f.value.index) == 1 \
                    and ctx.lookup("reflect") is None and "reflect" not in self.fns:
                bt = self.type_from_expr(f.value.index[0])
                rt = self.resolve_type(bt)
                base = {"list": "List", "dict": "Dict", "set": "Set", "optional": "Optional"}.get(rt.kind)
                if base is None and rt.kind == "struct" and rt.name in self.structs:
                    base = self.structs[rt.name].decl.name  # (a user struct: its name without parameters)
                if base is None:
                    raise err(sp, f"reflect[{rt}].base_name() (Mojo's spelling of this type is not modeled)")
                return self.str_lit(base, ctx)  # `reflect[T].base_name()`
            if f.attr == "name" and not e.args and not e.kwargs and isinstance(f.value, A.Subscript) \
                    and isinstance(f.value.value, A.Name) and f.value.value.id == "reflect" and len(f.value.index) == 1 \
                    and ctx.lookup("reflect") is None and "reflect" not in self.fns and "reflect" not in self.generic_fns:
                rt = self.resolve_type(self.type_from_expr(f.value.index[0]))
                return self.str_lit(self.reflect_name(rt, sp), ctx)  # `reflect[T].name()`: a compile-time string
            if self.arc_imported and isinstance(f.value, A.Subscript) and not f.value.index and f.value.kw is None \
                    and not ctx.in_spec:
                apt = self.peek_type(f.value.value, ctx)
                if apt is not None and apt.kind == "arc":
                    return self.arc_method(f, apt, e, ctx)
            if f.attr in ("__int__", "__float__") and not e.args and not e.kwargs:
                pt_ = self.peek_type(f.value, ctx)
                if pt_ is not None and (pt_.is_int or pt_.kind == "float" or pt_ == BOOL):
                    conv = "Int" if f.attr == "__int__" else "Float64"
                    return self.expr(A.Call(sp, A.Name(sp, conv), [f.value]), ctx)  # Intable / Floatable builtins
            recv, rt = self.expr(f.value, ctx)
            if f.attr == "__bool__" and not e.args and not e.kwargs and rt.kind != "struct":
                return self.truthy(recv, rt, sp, ctx), BOOL  # `x.__bool__()` of a builtin value: its truthiness
            if f.attr == "copy" and not e.args and self.is_copy_type(rt):
                return recv, rt  # copying a trivially copyable value
            if rt.kind == "list":
                return self.list_method(f, rt, e, ctx)
            if rt.kind == "optional":
                return self.optional_method(f, recv, rt, e, ctx)
            if rt.kind in ("dict", "set"):
                return self.dict_method(f, rt, e, ctx)
            if rt.kind in ("string", "sstr"):
                return self.string_method(f, recv, rt, e, ctx)
            if rt.kind == "simd":
                return self.simd_method(f, recv, rt, e, ctx)
            if rt.kind == "variant" and f.attr == "copy" and not e.args:
                if ctx.in_spec or not self._copyable_field(rt):
                    raise err(sp, f".copy() of {rt}")
                return f"{recv}.m2v_copy()", rt
            if rt.kind == "struct":
                info = self.structs[rt.name]
                if f.attr == "copy" and not e.args:
                    if not info.copy_ok:
                        raise err(sp, f"`{rt.name}` is not Copyable (or has fields that cannot be copied yet)")
                    if ctx.in_spec:
                        raise err(sp, ".copy() in a spec")
                    return (recv if info.is_copy else f"{recv}.m2v_copy()"), rt
                if f.attr not in info.methods and f.attr in info.generic_methods:
                    return self.generic_method_call(info, f.attr, f.value, e, ctx)
                if f.attr in info.methods and f.attr in info.generic_methods:
                    n_ = len(e.args) + len(e.kwargs)
                    fits = [g for g in info.methods[f.attr] if g.params and g.params[0].name == "self"
                            and len(g.params) - 1 >= n_
                            and sum(1 for p in g.params[1:] if getattr(p, "default", None) is None) <= n_]
                    if not fits:
                        # (`__exit__(self)` and `__exit__[E](self, err: E)`: no non-generic overload takes these)
                        return self.generic_method_call(info, f.attr, f.value, e, ctx)
                if f.attr not in info.methods:
                    raise err(sp, f"`{rt.name}` has no method `{f.attr}`")
                return self.method_call(info, f.attr, f.value, e.args, e.kwargs, ctx, sp)
            if rt.is_int and f.attr == "is_power_of_two" and not e.args and not e.kwargs and self._effect_free(f.value):
                # Int.is_power_of_two(): `x > 0 and x & (x - 1) == 0` (std/builtin/int.mojo)
                x, sp_ = f.value, e.span
                cond = A.BoolOp(sp_, "and", [A.Compare(sp_, x, [">"], [A.IntLit(sp_, 0)]),
                                             A.Compare(sp_, A.BinOp(sp_, "&", x, A.BinOp(sp_, "-", x, A.IntLit(sp_, 1))),
                                                       ["=="], [A.IntLit(sp_, 0)])])
                return self.expr(cond, ctx)
            if rt.kind == "token" and rt.name == "PtrPointsTo" and ctx.in_spec:
                return self.ptr_perm_spec(f.attr, recv, rt, e)
            if rt.kind == "token" and rt.name.startswith("Permission") and ctx.in_spec:
                return self.atomic_perm_spec(f.attr, recv, rt, e)
            if rt.kind == "token" and rt.name == "PointsTo" and ctx.in_spec and not e.args:
                # `old(perm).value()` and other permission expressions in specs
                if f.attr in ("id", "is_init", "is_uninit"):
                    return f"{recv}.{f.attr}()", (RType("cellid") if f.attr == "id" else BOOL)
                if f.attr == "value":
                    et = rt.args[0]
                    return (f"({recv}.value() as int)", SPECINT) if et.is_int else (f"{recv}.value()", et)
            if rt == ERROR and f.attr == "get_stack_trace" and not e.args and not e.kwargs and not ctx.in_spec:
                # whether a trace was captured depends on MOJO_ENABLE_STACK_TRACE, and its text on the binary:
                # opaque (the run stops, "not comparable")
                ot = optional_of(STRING)
                return (f"{{ mojo_opaque_unrun(\"Error.get_stack_trace\"); None::<{STRING.rust()}> }}", ot)
            raise err(sp, f"method call on {rt}")
        raise err(sp, "unsupported call")

    def default_value(self, t: RType, e: A.Call, ctx: Ctx) -> tuple[str, RType]:
        """`T()` for a type: integers are 0, Bool is False, structs use their initializer."""
        if t.is_int or t == BOOL:
            if e.args or e.kwargs:
                raise err(e.span, f"{t}(...) through an associated type")
            return ("false", BOOL) if t == BOOL else self.int_lit(0, t, ctx, e.span)
        if t.kind == "struct":
            return self.construct(self.structs[t.name], replace(e, params=[]), ctx)
        raise err(e.span, f"constructing {t} through an associated type")

    def generic_method_call(self, info: StructInfo, name: str, recv: Optional[A.Expr], e: A.Call,
                            ctx: Ctx) -> tuple[str, RType]:
        """A method with its own compile-time parameters: instantiated per binding, like generic functions (§7)."""
        errors = []
        for d in info.generic_methods[name]:
            saved = (self.tenv, self.cur_struct)
            self.tenv, self.cur_struct = dict(info.tenv), info.name
            try:
                pre: dict[str, Binding] = {}
                if recv is not None and d.self_type is not None:
                    # a legacy explicit self type (`self: Container[T]`): its parameters bind from the receiver
                    rt = self.peek_type(recv, ctx)
                    if rt is not None:
                        self.unify(d.self_type, rt, {mp.name: mp for mp in d.metaparams}, pre, e.span)
                binds = self.infer_bindings(d, e, ctx, pre)
            except TranslateError as ex:
                errors.append(ex.msg)
                continue
            finally:
                self.tenv, self.cur_struct = saved
            sig = self.instantiate_method(info, d, binds, e.span)
            has_self = bool(sig.params) and sig.params[0].name == "self"
            if has_self != (recv is not None):
                errors.append("static/instance mismatch")
                continue
            return self.user_call(sig, ([recv] if recv is not None else []) + e.args, e.kwargs, ctx, e.span)
        raise err(e.span, f"cannot instantiate `{info.name}.{name}`: " + "; ".join(errors))

    def instantiate_method(self, info: StructInfo, d: A.FuncDef, binds: dict[str, Binding], sp: Span) -> FnSig:
        group = info.generic_methods[d.name]
        key = d.name + "__" + "__".join(binding_key(binds[mp.name]) for mp in d.metaparams)
        if len(group) > 1:
            key += f"__o{group.index(d)}"
        ikey = f"{info.name}::{key}"
        if ikey in self.instances:
            return self.instances[ikey]
        tenv = {**info.tenv, **binds}
        saved = (self.tenv, self.cur_struct)
        self.tenv, self.cur_struct = tenv, info.name
        try:
            sig = self.signature(d, struct=info.name)
        finally:
            self.tenv, self.cur_struct = saved
        body_tenv = dict(binds)
        for mp in d.metaparams:
            if mp.name in sig.fn_params:
                body_tenv[mp.name] = sig.fn_params[mp.name]
        sig.tenv = body_tenv
        sig.rust = rname(key)
        self.instances[ikey] = sig
        self.pending_fns.append(sig)
        return sig

    def call_fnref(self, fr: FnRef, e: A.Call, ctx: Ctx) -> tuple[str, RType]:
        """Call a function bound to a parameter. A lifted closure's capture parameters come first; `fr.caps`
        says what to pass for them in the current scope (closure conversion)."""
        sig = fr.sig
        n = len(fr.caps)
        args = list(e.args)
        if n:
            params = [replace(p, hidden=c[2]) for p, c in zip(sig.params[:n], fr.caps)] + sig.params[n:]
            sig = replace(sig, params=params)
            if any(c[0] == "mut" for c in fr.caps) and not ctx.in_spec and not e.kwargs \
                    and any(isinstance(a, A.Call) for a in args):
                # `add(add(x))` with a `mut` capture: the argument calls run first (as in Mojo), into temporaries,
                # so the capture is not borrowed twice at once
                args = self.hoist_operands(args, ctx, e.span)  # (in order; effect-free arguments stay in place)
        return self.user_call(sig, args, e.kwargs, ctx, e.span)

    def requires_of(self, fr: FnRef, e: A.Call, ctx: Ctx) -> tuple[str, RType]:
        """`f.requires(args)` in a spec: the precondition of the function bound to `f` (closure specs)."""
        sig = fr.sig
        if not sig.decl.specs.requires:
            return "true", BOOL
        name = self.req_fn(sig)
        if name is None:
            raise err(e.span, f"the precondition of `{sig.name}` cannot be stated as a spec function")
        n = len(fr.caps)
        if n:
            sig = replace(sig, params=[replace(p, hidden=c[2]) for p, c in zip(sig.params[:n], fr.caps)] + sig.params[n:])
        req_sig = replace(self._twin_sig(sig), rust=name, ret=BOOL)
        return self.user_call(req_sig, e.args, e.kwargs, ctx, e.span)

    def ensures_of(self, fr: FnRef, e: A.Call, ctx: Ctx) -> tuple[str, RType]:
        """`f.ensures(args, r)` in a spec: `f`'s postcondition for arguments `args` and result `r` (exactly its
        @ensures clauses, as Verus defines it for closures and functions)."""
        sig = fr.sig
        if sig.raises:
            raise err(e.span, "f.ensures(...) of a raising function")
        unit = sig.ret == UNIT  # then `f.ensures(args)` (no result argument)
        name = self.ens_fn(sig)
        if name is None:
            raise err(e.span, f"the postcondition of `{sig.name}` cannot be stated as a spec function")
        n = len(fr.caps)
        if n:
            sig = replace(sig, params=[replace(p, hidden=c[2]) for p, c in zip(sig.params[:n], fr.caps)] + sig.params[n:])
        tw = self._twin_sig(sig)
        ens_sig = replace(tw, rust=name, ret=BOOL,
                          params=list(tw.params) + ([] if unit else
                                                    [ParamInfo("m2v_result", "read", self.spec_type(sig.ret))]))
        return self.user_call(ens_sig, e.args, e.kwargs, ctx, e.span)

    def ens_fn(self, sig: FnSig) -> Optional[str]:
        key = ("ens", sig.owner, sig.rust)
        if key in self.req_fns:
            return self.req_fns[key]
        if any(p.conv != "read" for p in sig.params) or sig.owner is not None:
            self.req_fns[key] = None
            return None
        name = f"m2v_ens_{sig.rust}"
        saved = (self.tenv, self.cur)
        self.tenv = dict(sig.tenv)
        self.cur = None
        rt = self.spec_type(sig.ret)
        try:
            ctx = Ctx(self._twin_sig(sig), "spec", in_spec=True, spec_clause="spec")
            for p in sig.params:
                ctx.declare(p.name, Var(rname(p.name), self.spec_type(p.type), "read"))
            if sig.ret != UNIT:
                ctx.declare("result", Var("m2v_result", rt, "result"))
            body = " && ".join(f"({c})" for c, _ in self.clause_codes(sig.decl.specs.ensures, ctx, "spec")) or "true"
        except TranslateError:
            self.req_fns[key] = None
            return None
        finally:
            self.tenv, self.cur = saved
        params = ", ".join([f"{rname(p.name)}: {self.spec_type(p.type).rust()}" for p in sig.params] +
                           ([] if sig.ret == UNIT else [f"m2v_result: {rt.rust()}"]))
        self.req_lines.append([f"pub open spec fn {name}({params}) -> bool {{", f"    {body}", "}"])
        self.req_fns[key] = name
        return name

    def req_fn(self, sig: FnSig) -> Optional[str]:
        """A spec function `m2v_req_<f>(args) -> bool` equal to `f`'s precondition, emitted next to `f`."""
        key = ("req", sig.owner, sig.rust)
        if key in self.req_fns:
            return self.req_fns[key]
        if any(p.conv != "read" for p in sig.params) or sig.owner is not None:
            self.req_fns[key] = None
            return None
        name = f"m2v_req_{sig.rust}"
        saved = (self.tenv, self.cur)
        self.tenv = dict(sig.tenv)
        self.cur = None
        try:
            ctx = Ctx(self._twin_sig(sig), "spec", in_spec=True, spec_clause="spec")
            for p in sig.params:
                ctx.declare(p.name, Var(rname(p.name), self.spec_type(p.type), "read"))
            body = " && ".join(f"({c})" for c, _ in self.clause_codes(sig.decl.specs.requires, ctx, "spec")) or "true"
        except TranslateError:
            self.req_fns[key] = None
            return None
        finally:
            self.tenv, self.cur = saved
        params = ", ".join(f"{rname(p.name)}: {self.spec_type(p.type).rust()}" for p in sig.params)
        self.req_lines.append([f"pub open spec fn {name}({params}) -> bool {{", f"    {body}", "}"])
        self.req_fns[key] = name
        return name

    def method_call(self, info: StructInfo, name: str, recv: A.Expr, args: list[A.Expr],
                    kwargs: list[tuple[str, A.Expr]], ctx: Ctx, sp: Span) -> tuple[str, RType]:
        cands = [g for g in info.methods[name] if g.params and g.params[0].name == "self"]
        if not cands:
            statics = [g for g in info.methods[name] if not g.params or g.params[0].name != "self"]
            if statics and isinstance(recv, A.Name):
                # `value.static_method(...)`: the receiver only names the type (a variable: not evaluated)
                return self.user_call(self.pick(statics, args, kwargs, ctx, sp), args, kwargs, ctx, sp)
            raise err(sp, f"`{info.name}.{name}` is static")
        if len(cands) > 1:
            # a method's own `where` clause (`where not conforms_to(Self, TrivialRegisterPassable)`) removes it
            saved_cs = self.cur_struct
            self.cur_struct = info.name
            try:
                cands = [g for g in cands if not g.decl.where or self.where_holds(g.decl.where,
                                                                                  {"Self": RType("struct", info.name)})]
            finally:
                self.cur_struct = saved_cs
        if len(cands) > 1 and len({g.decl.self_convention for g in cands}) > 1:
            # overloads on the self convention: `(x^).m()` takes the `var self` one, any other receiver the others
            moved = isinstance(recv, A.Transfer)
            by_conv = [g for g in cands if (g.decl.self_convention == "var") == moved]
            if by_conv:
                cands = by_conv
        sig = self.pick(cands, [recv] + args, kwargs, ctx, sp)
        return self.user_call(sig, [recv] + args, kwargs, ctx, sp)

    # ---- argument binding and overload resolution (P13)

    def bind_args(self, sig: FnSig, args: list[A.Expr], kwargs: list[tuple[str, A.Expr]], sp: Span) -> list[A.Expr]:
        # arguments for function-bound parameters are consumed by monomorphization
        fn_idx = [i for i, p in enumerate(sig.decl.params) if p.name in sig.fn_params and i < len(args)]
        args = [a for i, a in enumerate(args) if i not in fn_idx]
        kwargs = [(k, v) for k, v in kwargs if k not in sig.fn_params]
        visible = [p for p in sig.params if p.hidden is None]
        hidden = [p for p in sig.params if p.hidden is not None]
        bound_visible = self._bind_visible(sig, visible, args, kwargs, sp)
        out = []
        it = iter(bound_visible)
        for p in sig.params:
            out.append(p.hidden if p.hidden is not None else next(it))
        return out

    def bind_regions(self, sig: FnSig, bound: list[A.Expr], ctx: Ctx, sp: Span) -> list[A.Expr]:
        """Each pointer argument brings its region: `&mut` regions may not alias (two pointers into the same
        allocation where one is `mut=True` would need two `&mut` to it)."""
        out = list(bound)
        uses: dict[str, list[bool]] = {}
        for j, p in enumerate(sig.params):
            if p.kind != "region":
                continue
            a = bound[j - 1]
            t = self.peek_type(a, ctx)
            if t is None or t.kind != "ptr":
                raise err(a.span, f"argument `{sig.params[j - 1].name}` of `{sig.name}` expects a pointer")
            _, key = self.ptr_parts(t)
            self.region_of(t, ctx, a.span)
            out[j] = A.Name(a.span, key)
            uses.setdefault(key, []).append(p.conv == "mut")
        for key, ms in uses.items():
            if len(ms) > 1 and any(ms):
                raise err(sp, f"two pointers into the same allocation passed to `{sig.name}` with mutable access "
                              "(aliasing)")
        return out

    def _bind_visible(self, sig: FnSig, params: list[ParamInfo], args: list[A.Expr],
                      kwargs: list[tuple[str, A.Expr]], sp: Span) -> list[A.Expr]:
        vi = next((i for i, p in enumerate(params) if p.kind == "variadic"), None)
        if vi is not None:
            # the positional arguments from the variadic parameter on are packed into its list
            if any(k == params[vi].name for k, _ in kwargs):
                raise err(sp, f"`{params[vi].name}` is variadic: pass its values positionally")
            if not (len(args) == vi + 1 and isinstance(args[vi], A.Name) and args[vi].id.startswith("m2v_mv_")):
                args = list(args[:vi]) + [A.ListLit(sp, list(args[vi:]))]  # (a `mut` pack is already a List)
        pi = next((i for i, p in enumerate(params) if p.kind == "pack"), None)
        if pi is not None:
            args = list(args[:pi]) + [A.TupleLit(sp, list(args[pi:]))]  # `*args: *Ts`: one tuple
        ki = next((i for i, p in enumerate(params) if p.kind == "kwvariadic"), None)
        if ki is not None:
            named = {p.name for p in params if p.kind != "kwvariadic"}
            extra = [(k, v) for k, v in kwargs if k not in named]
            kwargs = [(k, v) for k, v in kwargs if k in named]
            pack: A.Expr = A.DictLit(sp, [(A.StrLit(sp, k), v) for k, v in extra]) if extra else A.InitList(sp, [], [])
            kwargs = kwargs + [(params[ki].name, pack)]
        if len(args) > len(params):
            raise err(sp, f"`{sig.name}` takes at most {len(params)} arguments")
        bound: list[Optional[A.Expr]] = [None] * len(params)
        for i, a in enumerate(args):
            if params[i].kind == "kwonly":
                raise err(a.span, f"argument `{params[i].name}` of `{sig.name}` is keyword-only")
            bound[i] = a
        names = [p.name for p in params]
        for k, v in kwargs:
            if k not in names:
                raise err(sp, f"`{sig.name}` has no argument `{k}`")
            i = names.index(k)
            if params[i].kind == "posonly":
                raise err(sp, f"argument `{k}` of `{sig.name}` is positional-only")
            if bound[i] is not None:
                raise err(sp, f"argument `{k}` given twice")
            bound[i] = v
        out: list[A.Expr] = []
        for p, b in zip(params, bound):
            if b is None:
                if p.default is None:
                    raise err(sp, f"missing argument `{p.name}` for `{sig.name}`")
                b = p.default
            out.append(b)
        return out

    @staticmethod
    def shadow_desc(fd: A.FuncDef) -> dict:
        """Which calls an overload left out of an opaque type could match: its positional argument count range,
        the names it takes by keyword, and its required keyword-only names."""
        pos = [q for q in fd.params if q.kind not in ("kwonly", "kwvariadic")]
        lo = len([q for q in pos if q.default is None and q.kind != "variadic"])
        hi = 10 ** 6 if any(q.kind == "variadic" for q in pos) else len(pos)
        return {"lo": lo, "hi": hi, "kw": [q.name for q in fd.params if q.kind != "posonly"],
                "kwreq": [q.name for q in fd.params if q.kind == "kwonly" and q.default is None],
                "anykw": any(q.kind == "kwvariadic" for q in fd.params)}

    @staticmethod
    def add_shadows(fd: A.FuncDef, shadow: list[dict]) -> A.FuncDef:
        old = [json.loads(d[11:]) for d in fd.other_decorators if d.startswith("m2v_shadow=")]
        rest = [d for d in fd.other_decorators if not d.startswith("m2v_shadow=")]
        return replace(fd, other_decorators=rest + ["m2v_shadow=" + json.dumps(sum(old, []) + shadow)])

    @staticmethod
    def shadow_hit(sh: dict, args: list, kwargs: list) -> bool:
        n_pos, kws = len(args), [k for k, _ in kwargs]
        if sh.get("any"):
            return sh["lo"] <= n_pos + len(kws) <= sh["hi"]  # (only the count of an unreadable signature is known)
        if n_pos > sh["hi"] or not set(sh["kwreq"]) <= set(kws):
            return False
        if not sh["anykw"] and not set(kws) <= set(sh["kw"]):
            return False
        return n_pos + len(kws) >= sh["lo"] + len(sh["kwreq"])

    def pick(self, cands: list[FnSig], args: list[A.Expr], kwargs: list[tuple[str, A.Expr]], ctx: Ctx, sp: Span) -> FnSig:
        for c_ in cands:
            for dec_ in c_.decl.other_decorators:
                if dec_.startswith("m2v_shadow=") and any(self.shadow_hit(sh, args, kwargs) for sh in json.loads(dec_[11:])):
                    raise err(sp, f"`{c_.name}` with these arguments: Mojo may select an overload the translator does "
                                  "not model (one whose signature it cannot read or that takes a `ref` argument)")
        if len(cands) == 1:
            return cands[0]
        ok: list[FnSig] = []
        for sig in cands:
            try:
                bound = self.bind_args(sig, args, kwargs, sp)
            except TranslateError:
                continue
            if self.trial_args(sig, bound, ctx):
                ok.append(sig)
        if len(ok) == 1:
            return ok[0]
        fixed = [c for c in ok if not any(p.kind == "variadic" for p in c.decl.params)]
        if len(ok) > 1 and len(fixed) == 1:
            return fixed[0]  # Mojo prefers an overload without a variadic parameter (observed, Mojo 1.2.0)
        if len(ok) > 1:
            # Mojo prefers the overload with the fewest implicit conversions (`@implicit` initializers): one whose
            # arguments all have its parameter types exactly wins
            exact = [c for c in ok if self.exact_args(c, self.bind_args(c, args, kwargs, sp), ctx)]
            if len(exact) == 1:
                return exact[0]
        tmp_args = all(isinstance(a, (A.IntLit, A.StrLit, A.BoolLit, A.FloatLit)) or self._is_temp(a) for a in args) \
            and not kwargs
        conv = lambda c: tuple("read" if p.conv == "var" and tmp_args else p.conv for p in c.params)  # noqa: E731
        if len(ok) > 1 and all("m2v_opaque" in c.decl.other_decorators for c in ok) \
                and len({(c.ret, conv(c)) for c in ok}) == 1:
            # (a literal or temporary argument: whether the callee consumes it or reads it is not observable)
            # overloads of an opaque type (or function) with one result type and the same argument conventions:
            # whichever Mojo selects, the result is an opaque value of that type and the arguments are used alike
            return ok[0]
        desc = ", ".join(f"{c.name}({', '.join(str(p.type) for p in c.params)})" for c in cands)
        if not ok:
            raise err(sp, f"no overload of `{cands[0].name}` matches these arguments; candidates: {desc}")
        raise err(sp, f"ambiguous call to overloaded `{cands[0].name}`; candidates: {desc}")

    def exact_args(self, sig: FnSig, bound: list[A.Expr], ctx: Ctx) -> bool:
        """Every argument has exactly its parameter's type, without an implicit conversion."""
        saved_pre, saved_tmp, saved_pend = list(ctx.pre), ctx.tmp, dict(ctx.pending)
        try:
            for p, a in zip(sig.params, bound):
                if p.hidden is not None or a is None:
                    continue
                t = self.place(a, ctx)[1] if p.conv == "mut" else self.expr(a, ctx)[1]
                if t != p.type and not (t.is_int and p.type.is_int and isinstance(a, A.IntLit)):
                    return False
            return True
        except TranslateError:
            return False
        finally:
            ctx.pre, ctx.tmp, ctx.pending = saved_pre, saved_tmp, saved_pend

    def trial_args(self, sig: FnSig, bound: list[A.Expr], ctx: Ctx) -> bool:
        saved_pre, saved_tmp, saved_pend = list(ctx.pre), ctx.tmp, dict(ctx.pending)
        try:
            for p, a in zip(sig.params, bound):
                if p.conv == "mut":
                    _, t = self.place(a, ctx)
                else:
                    _, t = self.expr(a, ctx, want=p.type)
                if not self.arg_compatible(t, p.type, ctx, sig):
                    return False
            return True
        except TranslateError:
            return False
        finally:
            ctx.pre, ctx.tmp, ctx.pending = saved_pre, saved_tmp, saved_pend

    def arg_compatible(self, t: RType, pt: RType, ctx: Ctx, sig: FnSig) -> bool:
        if t == pt:
            return True
        if t.kind == "ptr" and pt.kind == "ptr":
            # the region travels separately; a mutable pointer may be passed where an immutable one is expected
            return t.args == pt.args and (self.ptr_parts(t)[0] or not self.ptr_parts(pt)[0])
        if t.kind == "raw" and pt.kind == "raw":
            return t.args == pt.args and (pt.name == "imm" or t.name == "mut")
        if ctx.in_spec or sig.mode != "exec":
            if t.is_integral and pt.is_integral:
                return True
            if pt.kind == "seq" and t.kind == "seq" and t.args[0].is_integral and pt.args[0].is_integral:
                return True
        return False

    def literal_vector(self, e: A.Expr, ctx: Ctx) -> bool:
        """`SIMD[dt, n](1, -2, ...)` / `Int32(5)` with literal arguments: a value without effects."""
        def lit(x: A.Expr) -> bool:
            x = x.operand if isinstance(x, A.UnaryOp) and x.op == "-" else x
            return isinstance(x, (A.FloatLit, A.IntLit, A.BoolLit))
        if isinstance(e, A.Call) and isinstance(e.func, A.Attribute) and e.func.attr == "single" and not e.args \
                and not e.kwargs and isinstance(e.func.value, A.Subscript) and isinstance(e.func.value.value, A.Name) \
                and e.func.value.value.id == "Layout" and ctx.lookup("Layout") is None:
            return True  # `Layout[T].single()`
        if isinstance(e, A.Call) and isinstance(e.func, A.Name) and e.func.id == "Layout" and not e.args \
                and ctx.lookup("Layout") is None and [k for k, _ in e.kwargs] == ["count"] and lit(e.kwargs[0][1]):
            return True  # `Layout[T](count=4)`
        if not isinstance(e, A.Call) or e.kwargs or not all(lit(a) for a in e.args):
            return False
        f = e.func.value if isinstance(e.func, A.Subscript) else e.func
        return isinstance(f, A.Name) and ctx.lookup(f.id) is None and f.id not in self.fns \
            and f.id in ("SIMD", "Scalar", "Float64", "Float32") + tuple(INT_TYPES)

    def expr_const(self, name: str, ctx: Ctx, want: Optional[RType], sp: Span) -> tuple[str, RType]:
        """A use of `comptime NAME = expr` (a struct, List, String... value): Mojo evaluates `expr` once, at
        compile time. Substituting it is the same value only if evaluating it has no effect (a `print` would
        happen at compile time, not at each use), so it must first translate as a spec expression."""
        typ, value = self.expr_consts[name]
        t = self.resolve_type(typ) if typ is not None else want
        lit = value.operand if isinstance(value, A.UnaryOp) and value.op == "-" else value
        if name not in self.expr_consts_ok and (isinstance(lit, (A.FloatLit, A.StrLit, A.IntLit, A.BoolLit))
                                                or self.literal_vector(value, ctx)
                                                or (self.has_float_lit(value) and self.literal_fraction(value) is not None)):
            self.expr_consts_ok[name] = True  # a literal has no effect (floats have no spec form to check it in)
        if name not in self.expr_consts_ok:
            saved = (self.cur,)
            try:
                probe = Ctx(None, "spec", in_spec=True, spec_clause="spec")
                self.expr(value, probe, t)
                self.expr_consts_ok[name] = True
            except TranslateError as ex:
                # an effect-free call is the same value wherever it is evaluated
                self.expr_consts_ok[name] = self.effect_free_call(value, ctx)
                self.expr_consts_why = ex.msg
            finally:
                (self.cur,) = saved
        if not self.expr_consts_ok[name]:
            raise err(sp, f"the comptime value `{name}` is not a pure expression the translator can evaluate "
                          f"(its value must translate as a specification)")
        code, vt = self.expr(value, ctx, t)
        return code, vt

    def init_list(self, e: Union[A.InitList, A.SetLit], ctx: Ctx, want: Optional[RType]) -> tuple[str, RType]:
        """`{a, k = b}` is `T(a, k = b)` for the type `T` the context expects (a variable's annotation, a
        parameter's type, a return type); `{}` of a List, Dict or Set is the empty collection."""
        sp = e.span
        args, kwargs = (e.args, e.kwargs) if isinstance(e, A.InitList) else (e.elts, [])
        if want is None:
            raise err(sp, "an initializer list `{...}` needs a known type (annotate the variable)")
        if want.kind == "struct":
            return self.construct(self.structs[want.name], A.Call(sp, A.Name(sp, want.name), list(args),
                                                                  list(kwargs)), ctx)
        if not args and not kwargs and want.kind == "list":
            return self.expr(A.ListLit(sp, []), ctx, want)
        if not args and not kwargs and want.kind == "optional" and not ctx.in_spec:
            return f"Option::<{want.args[0].rust()}>::None", want  # `{}` of an Optional: empty
        if not args and not kwargs and want.kind in ("dict", "set") and not ctx.in_spec:
            return f"{want.rust().split('<')[0]}::new()", want  # as `Dict[K, V]()`
        if not args and not kwargs and want.kind == "simd":
            et = want.args[0]
            z = A.BoolLit(sp, False) if et == BOOL else A.FloatLit(sp, "0.0") if et.kind == "float" else A.IntLit(sp, 0)
            if not ctx.in_spec:
                code, zt = self.expr(z, ctx, et)  # `SIMD[...]()` and `{}`: every lane zero (observed, Mojo 1.2)
                if zt == et:
                    return self.splat(code, want, ctx), want
        raise err(sp, f"an initializer list for {want}")

    @staticmethod
    def _auto_pow_trigger(body: A.Expr, names: set[str]) -> A.Expr:
        """`exists(Int, lambda k: x == 2 ** k)`: the bound variable occurs only in an exponent, under the cast to
        `nat` that Verus's trigger inference does not look through. With no `trigger()` and no other candidate
        (an index or a call that mentions a bound variable), the powers are the triggers."""
        def mentions(x: object) -> bool:
            if isinstance(x, A.Name):
                return x.id in names
            if isinstance(x, A.Lambda):
                return False
            if isinstance(x, A.Expr):
                return any(mentions(y) for val in vars(x).values()
                           for y in (val if isinstance(val, (list, tuple)) else [val]))
            return False

        def candidate(x: object) -> bool:
            if isinstance(x, A.Lambda) or not isinstance(x, A.Expr):
                return False
            if isinstance(x, A.Call) and isinstance(x.func, A.Name) and x.func.id == "trigger":
                return True
            if isinstance(x, A.Subscript) and mentions(x):
                return True
            if isinstance(x, A.Call) and not (isinstance(x.func, A.Name) and (x.func.id in INT_TYPES or x.func.id in (
                    "implies", "iff"))) and mentions(x):
                return True
            return any(candidate(y) for val in vars(x).values() for y in (val if isinstance(val, (list, tuple)) else [val]))

        def has_pow(x: object) -> bool:
            if isinstance(x, A.BinOp) and x.op == "**" and mentions(x.right):
                return True
            if isinstance(x, A.Lambda) or not isinstance(x, A.Expr):
                return False
            return any(has_pow(y) for val in vars(x).values() for y in (val if isinstance(val, (list, tuple)) else [val]))

        if candidate(body) or not has_pow(body):
            return body

        def rewrite(x: object) -> object:
            if isinstance(x, list):
                return [rewrite(y) for y in x]
            if isinstance(x, tuple):
                return tuple(rewrite(y) for y in x)
            if isinstance(x, A.Lambda) or not isinstance(x, A.Expr):
                return x
            if isinstance(x, A.BinOp) and x.op == "**" and mentions(x.right):
                return A.Call(x.span, A.Name(x.span, "trigger"), [x])
            return replace(x, **{k: rewrite(v) for k, v in vars(x).items() if isinstance(v, (A.Expr, list, tuple))})

        return rewrite(body)  # type: ignore[return-value]

    def prelude_arg(self, a: A.Expr, kind: str, name: str, ctx: Ctx, sp: Span) -> str:
        """An argument of a prelude specification or lemma: an integer cast to `kind`, or ("seq") a `List[Int]`'s
        Seq<i64> view (the prelude states these over Int lists only)."""
        if kind == "listvar":
            # the exec List itself (the fact is about Mojo Lists, so only a List variable qualifies)
            v = ctx.lookup(a.id) if isinstance(a, A.Name) else None
            if v is None or v.type.kind != "list":
                raise err(sp, f"`{name}` takes a List variable")
            return f"*{v.rust}" if v.conv in ("read", "mut") else v.rust
        c, t = self.expr(a, ctx)
        if kind == "seq":
            if t != seq_of(INT):
                raise err(sp, f"`{name}` takes a List[Int] here")
            return c
        return f"({c}) as {kind}"

    def user_call(self, sig: FnSig, args: list[A.Expr], kwargs: list[tuple[str, A.Expr]], ctx: Ctx,
                  sp: Span) -> tuple[str, RType]:
        if sig.owner is None and "m2v_opaque" in sig.decl.other_decorators and ctx.mode == "exec" and not ctx.in_spec:
            tsig = self.transparent_function(sig, ctx)
            if tsig is not None:
                if apilog.LOG and not self._peeking:
                    self.apihits.add(self.opaque_qual(sig.decl), "opaque" if "m2v_exact_body" in tsig.decl.other_decorators
                                     else "precise")
                return self.user_call(tsig, args, kwargs, ctx, sp)
        if apilog.LOG and not self._peeking and "m2v_opaque" in sig.decl.other_decorators:
            self.apihits.add(self.opaque_qual(sig.decl), "opaque")
        if sig.owner is not None and "m2v_opaque" in sig.decl.other_decorators:
            for t in [p.type for p in sig.params] + [sig.ret]:
                if not self.opaque_value(t, set()):
                    raise err(sp, f"the opaque stdlib method `{sig.name}` would receive or return {t}: only values "
                                  "(no pointers, spans, references or ghost state) pass opaque calls")
        if sig.span_view is not None:
            raise SpanViewUse(sp, f"the Span `{sig.name}` returns: pass it to a Span argument or bind it with `var` (a "
                                  f"view of its argument `{sig.span_view}`)")
        if ctx.in_spec and sig.mode == "exec":
            twin = self.twin_of(sig)
            if twin is None:
                raise err(sp, f"calling executable function `{sig.name}` from a spec: it is not a pure single-expression "
                              "function, so mark a separate @spec function (P30)")
            sig = twin
        bound = self.bind_args(sig, args, kwargs, sp)
        if any(p.kind == "region" for p in sig.params) and not ctx.in_spec:
            raw = [j - 1 for j, p in enumerate(sig.params) if p.kind == "region"
                   and (self.peek_type(bound[j - 1], ctx) or UNIT).kind == "raw"]
            if raw:
                # an untracked pointer where the function takes a region pointer: an instance of the function with
                # those parameters untracked (it then never verifies, as every use of untracked memory)
                return self.user_call(self.raw_instance(sig, [sig.params[j].name for j in raw], sp), args, kwargs,
                                      ctx, sp)
        if any(p.kind == "region" for p in sig.params):
            bound = self.bind_regions(sig, bound, ctx, sp)
        if not ctx.in_spec and sig.mode == "spec":
            raise err(sp, f"calling @spec function `{sig.name}` from executable code")
        if sig.mode == "proof" and not (ctx.in_spec or ctx.mode == "proof"):
            raise err(sp, f"lemma `{sig.name}` must be used via use_lemma() or prove(..., by=)")
        out: list[str] = []
        last_span: Optional[SpanRec] = None
        span_roots: list[tuple[str, bool]] = []
        if sig.is_async and any(p.type.kind == "span" for p in sig.params):
            raise err(sp, f"passing a Span to the async function `{sig.name}`")
        for p, a in zip(sig.params, bound):
            pt = p.type
            if p.kind in ("span_off", "span_len"):
                assert last_span is not None
                out.append(last_span.off if p.kind == "span_off" else last_span.len)
                continue
            if pt.kind == "token":
                if ctx.in_spec:
                    raise err(a.span, "passing a token in a spec")
                ref = self.token_arg(a, pt, p.conv, ctx)
                out.append(ref if sig.mode == "proof" else f"Tracked({ref})")
                continue
            if pt.kind == "span":
                if ctx.in_spec:
                    raise err(a.span, "a Span argument in a spec")
                r = self.span_of(a, ctx)
                if r is None:
                    raise err(a.span, f"argument `{p.name}` of `{sig.name}` expects a Span (a List, Array, slice or Span)")
                if r.et != pt.args[0]:
                    raise err(a.span, f"argument `{p.name}` expects a Span of {pt.args[0]}, got one of {r.et}")
                mut = pt.name == "mut"
                if mut and not r.mut:
                    raise err(a.span, f"argument `{p.name}` of `{sig.name}` needs a mutable Span (its base is not mutable)")
                span_roots.append((r.base, mut))
                out.append(self.span_base_exec(r, ctx, mut, a.span))
                last_span = r
                continue
            if p.conv == "mut":
                if ctx.in_spec:
                    raise err(a.span, "`mut` argument in a spec")
                place, t = self.place(a, ctx)
                if t != pt:
                    raise err(a.span, f"argument `{p.name}` expects {pt}, got {t}")
                v = ctx.lookup(a.id) if isinstance(a, A.Name) else None
                if v is not None and v.conv == "mut":
                    out.append(v.rust)  # already a `&mut`; Rust reborrows it
                else:
                    out.append(f"&mut {place}")
                continue
            a = self.float_literal_for(a, pt) if not ctx.in_spec else a  # `f(0)` of a float parameter
            code, t = self.expr(a, ctx, want=pt, consume=(p.conv == "var"))
            if not self.arg_compatible(t, pt, ctx, sig):
                raise err(a.span, f"argument `{p.name}` expects {pt}, got {t}")
            if (ctx.in_spec or sig.mode != "exec") and pt.is_int and t != pt and t.is_integral:
                code = self.spec_coerce(a, ctx, pt)  # a fixed-width spec parameter
                out.append(code)
                continue
            if ctx.in_spec or sig.mode != "exec":
                if pt == SPECNAT and t.is_integral and t != SPECNAT:
                    raw = _strip_as_int(code) if self.static_type(a, ctx) == SPECNAT else None
                    # a nat value passes as itself (a cast round trip would hide it from triggers)
                    code = raw if raw is not None else f"(({code}) as nat)"  # Verus coerces int -> nat only explicitly
                elif pt.is_spec_int and t.is_int:
                    code = f"({code} as int)"
                elif pt.kind in ("struct", "variant") and isinstance(a, A.Name):
                    av = ctx.lookup(a.id)
                    if av is not None and av.conv in ("read", "mut") and not self.is_copy_type(av.type) \
                            and ctx.mode == "exec" and not code.startswith("(*"):
                        code = f"(*{code})"  # spec functions take structs by value; the argument is a reference
                out.append(code)
                continue
            if p.conv == "read" and not self.is_copy_type(pt):
                v = ctx.lookup(a.id) if isinstance(a, A.Name) else None
                if v is not None and v.type != pt:
                    code = f"&{code}"  # a converted value (an implicit `Some(x)`)
                elif v is not None and v.conv == "read":
                    pass  # already a shared reference
                elif v is not None and v.conv == "mut":
                    code = f"&*{code}"
                else:
                    code = f"&{code}"
            elif p.conv == "var" and not self.is_copy_type(pt) and not isinstance(a, A.Transfer) \
                    and not self._is_temp(a) and pt.kind != "string":
                raise err(a.span, f"passing `{pt}` to a `var` argument needs `^` or `.copy()`")
            out.append(code)
        if span_roots:
            # a mutable Span borrows its whole base: no other argument may reach the same variable (aliasing)
            for k, (root, mut) in enumerate(span_roots):
                others = [r2 for j, (r2, _) in enumerate(span_roots) if j != k] + [
                    self.arg_root(a) for p, a in zip(sig.params, bound)
                    if p.type.kind != "span" and p.hidden is None]
                if mut and root in others:
                    raise err(sp, f"`{root}` is passed to `{sig.name}` through a mutable Span and another argument "
                                  "(aliasing)")
        callee = sig.rust if sig.owner is None else f"{rname(sig.owner)}::{sig.rust}"
        if not ctx.in_spec and sig.mode == "exec":
            out += self.heap_args(self.fn_key(sig) or "", ctx)
        if sig.is_async and not ctx.in_spec:
            if ctx.run_now:
                pass
            elif ctx.await_call is sp:
                ctx.await_call = None  # `await f(...)`: the coroutine runs right here
            else:
                return self.make_coroutine(sig, callee, bound, out, ctx, sp)
        code = f"{callee}({', '.join(out)})"
        if sig.raises:
            return self.raising_call(code, sig, ctx, sp), sig.ret
        if ctx.in_spec and sig.ret.is_int:
            return (code, sig.ret) if ctx.bv else (f"({code} as int)", SPECINT)
        return code, sig.ret

    # ---- async (coroutines are lazy: the body runs when awaited; docs/semantics-facts.md, Phase 4a)

    @staticmethod
    def arg_root(a: A.Expr) -> Optional[str]:
        while isinstance(a, (A.Attribute, A.Subscript, A.Transfer)):
            a = a.value
        return a.id if isinstance(a, A.Name) else None

    def make_coroutine(self, sig: FnSig, callee: str, bound: list[A.Expr], codes: list[str], ctx: Ctx,
                       sp: Span) -> tuple[str, RType]:
        """A call to an async function that is not awaited on the spot: a pending coroutine.

        Arguments are evaluated now (into temps, Mojo's evaluation order); the call happens at `await`. Mojo
        does not protect a pending coroutine's borrowed arguments (no origin checks, observed), so the
        translator does: `mut` arguments are exclusive and frozen for reads and writes, borrowed ones are
        frozen for writes, until the await."""
        if ctx.no_hoist:
            raise err(sp, "creating a coroutine inside a condition")
        cid = ctx.fresh("co")
        temps: list[str] = []
        excl: set[str] = set()
        shared: set[str] = set()
        for p, a, code in zip(sig.params, bound, codes):
            t = ctx.fresh("ca")
            if p.conv == "mut" and not code.startswith("&mut"):
                # the argument is itself a `mut` reference (the caller's parameter): reborrow it, so the
                # caller can use it again once the coroutine has been awaited
                code = f"&mut *{code}"
            ctx.pre.append((f"let {t} = {code};", sp))
            temps.append(t)
            root = self.arg_root(a)
            if root is None or ctx.lookup(root) is None:
                continue
            if p.conv == "mut":
                excl.add(root)
            elif p.conv == "read" and (p.by_ref or not self.is_copy_type(p.type)):
                shared.add(root)  # held by reference (trivially copyable plain arguments are copied, observed)
        self.check_footprint(excl, shared, ctx, sp, f"coroutine `{sig.name}(...)`")
        self.coros[cid] = (f"{callee}({', '.join(temps)})", sig)
        self.coro_depth[cid] = ctx.block_depth
        self.keepalive[cid] = excl | shared
        ctx.pending[cid] = (excl, shared, f"coroutine `{sig.name}(...)`")
        return cid, RType("coro", cid, (sig.ret,))

    def check_keepalive(self, cid: str, rest: list[A.Stmt], sp: Span) -> None:
        """Mojo destroys a value after its last syntactic use and does not count pending coroutines/tasks as
        uses (MOCO-771; observed: a task reading a borrowed List read freed memory, a task writing a `mut`
        List that was not used afterwards crashed the runtime). So every root a coroutine/task holds by
        reference must be read by executable code after the await/join in the same block."""
        for root in sorted(self.keepalive.get(cid, ())):
            if not any(self._reads(st, root) for st in rest):
                what = self.coros[cid][1].name
                raise err(sp, f"`{root}` is held by reference by `{what}(...)` but is not used after the "
                              f"await/join, so Mojo may destroy it while the task still runs (MOCO-771); "
                              f"use `{root}` after the join")

    def _reads(self, x: object, root: str) -> bool:
        """Executable (non-erased) code reads variable `root`."""
        if isinstance(x, A.SpecStmt):
            return False
        if isinstance(x, A.Name):
            return x.id == root
        if isinstance(x, A.Assign) and isinstance(x.target, A.Name):
            return self._reads(x.value, root)
        if isinstance(x, (A.Expr, A.Stmt)):
            for val in vars(x).values():
                for y in (val if isinstance(val, (list, tuple)) else [val]):
                    if isinstance(y, tuple):
                        if any(self._reads(z, root) for z in y):
                            return True
                    elif self._reads(y, root):
                        return True
        return False

    def check_footprint(self, excl: set, shared: set, ctx: Ctx, sp: Span, what: str) -> None:
        """No two pending coroutines/tasks may conflict: exclusive roots are disjoint from every other footprint."""
        for other_ex, other_sh, other in ctx.pending.values():
            clash = (excl & (other_ex | other_sh)) | (shared & other_ex)
            if clash:
                raise err(sp, f"{what} and pending {other} both use `{sorted(clash)[0]}`, and one of them mutates it "
                              "(a data race when they run concurrently; Mojo does not check this)")

    def pending_use(self, name: str, write: bool, ctx: Ctx, sp: Span) -> None:
        if ctx.in_spec:
            return
        for ex, sh, what in ctx.pending.values():
            if name in ex or (write and name in sh):
                raise err(sp, f"`{name}` is {'mutably ' if name in ex else ''}borrowed by pending {what} until it is "
                              "awaited/joined")

    def await_expr(self, e: A.Await, ctx: Ctx) -> tuple[str, RType]:
        if ctx.in_spec:
            raise err(e.span, "`await` in a spec")
        sig = ctx.sig
        if sig is None or not sig.is_async:
            raise err(e.span, "`await` outside an async function (use _run(...) or a task from sync code)")
        v = e.value.value if isinstance(e.value, A.Transfer) else e.value
        if isinstance(v, A.Call):
            ctx.await_call = v.span
            try:
                code, t = self.expr(v, ctx)
            finally:
                pending = ctx.await_call
                ctx.await_call = None
            if pending is not None:
                raise err(e.span, "`await` of something that is not a coroutine")
            return code, t
        if isinstance(v, A.Name):
            return self.join(v, ctx, e.span, "await")
        raise err(e.span, "`await` of an expression (await a call, a coroutine, a task or a TaskGroup)")

    def join(self, n: A.Name, ctx: Ctx, sp: Span, how: str) -> tuple[str, RType]:
        """Run a pending coroutine/task now (its arguments were evaluated at creation).

        Tasks really run in parallel on AsyncRT's thread pool; with the footprint checks (disjoint exclusive
        roots, frozen in the creator until the join) every interleaving has the effect of running them here,
        in creation order."""
        var = ctx.lookup(n.id)
        if var is not None and var.conv == "taskgroup":
            for cid in self.groups[var.rust]:
                code = self.join_id(cid, ctx, sp, n.id)
                loop = self.par_loops.pop(cid, None)
                if loop is None:
                    ctx.pre.append((f"{code};", sp))
                    continue
                # a parallel for-loop of tasks: verified as the sequential loop (disjoint footprints)
                ctx.run_now += 1
                try:
                    self.stmt(loop, ctx)
                finally:
                    ctx.run_now -= 1
            self.groups[var.rust] = []
            return "()", UNIT
        if var is None or var.conv not in ("coro", "task"):
            raise err(sp, f"`{how}` of `{n.id}`, which is not a pending coroutine or task")
        cid = var.rust
        code = self.join_id(cid, ctx, sp, n.id)
        return code, self.coros[cid][1].ret

    def join_id(self, cid: str, ctx: Ctx, sp: Span, name: str) -> str:
        if cid not in ctx.pending:
            raise err(sp, f"`{name}` was already awaited/joined")
        if self.coro_depth[cid] != ctx.block_depth:
            raise err(sp, f"`{name}` must be awaited/joined in the block that created it")
        if ctx.no_hoist:
            raise err(sp, "joining inside a condition (bind the result first)")
        del ctx.pending[cid]
        return self.coros[cid][0]

    def parallel_for(self, s: A.For, ctx: Ctx) -> bool:
        """`for i in range(...): tg.create_task(work(xs, i, ...))` (the stdlib's way to write parallelize).

        Sound to verify as the sequential loop at `tg.wait()` when the tasks cannot interfere: every `mut`
        argument is a list that `work` touches only as `p[idx]` for its own index argument `idx` (syntactic
        check), so the tasks write disjoint elements and read nothing another task writes. Everything the
        arguments and bounds mention is frozen until the join, so evaluating them there gives the same values."""
        body = [st for st in s.body if not isinstance(st, A.Pass)]
        if len(body) != 1 or not isinstance(body[0], A.ExprStmt):
            return False
        call = body[0].value
        if not (isinstance(call, A.Call) and isinstance(call.func, A.Attribute) and call.func.attr == "create_task"
                and isinstance(call.func.value, A.Name) and len(call.args) == 1 and isinstance(call.args[0], A.Call)):
            return False
        gv = ctx.lookup(call.func.value.id)
        if gv is None or gv.conv != "taskgroup":
            return False
        sp = s.span
        it = s.iter
        if not (isinstance(it, A.Call) and isinstance(it.func, A.Name) and it.func.id == "range") or s.orelse \
                or s.target_kind != "plain":
            raise err(sp, "a parallel task loop must be a plain `for i in range(...)` without else")
        task = call.args[0]
        if not (isinstance(task.func, A.Name) and task.func.id in self.fns and len(self.fns[task.func.id]) == 1):
            raise err(sp, "the task in a parallel loop must call a (non-overloaded) async function")
        tsig = self.fns[task.func.id][0]
        if not tsig.is_async or tsig.ret != UNIT or tsig.fn_params or task.kwargs:
            raise err(sp, "the task in a parallel loop must be an async function returning None")
        bound = self.bind_args(tsig, task.args, [], sp)
        idx_params = [p.name for p, a in zip(tsig.params, bound) if isinstance(a, A.Name) and a.id == s.target]
        excl: set[str] = set()
        shared: set[str] = set()
        frozen_names: set[str] = set()

        def names_of(x: object) -> None:
            if isinstance(x, A.Name) and x.id != s.target and ctx.lookup(x.id) is not None:
                frozen_names.add(x.id)
            elif isinstance(x, A.Call):
                raise err(sp, "parallel loop bounds and task arguments must not call functions")
            elif isinstance(x, A.Expr):
                for val in vars(x).values():
                    for y in (val if isinstance(val, list) else [val]):
                        names_of(y)
        for a in it.args:
            names_of(a)
        for p, a in zip(tsig.params, bound):
            if p.conv == "mut":
                if not isinstance(a, A.Name) or ctx.lookup(a.id) is None:
                    raise err(a.span, f"`mut` argument `{p.name}` of a parallel task must be a variable")
                if p.type.kind != "list" or len(idx_params) != 1:
                    raise err(a.span, f"`mut` argument `{p.name}` of a parallel task: only a List indexed by the "
                                      "task's own index is allowed (tasks would race)")
                self.check_partitioned(tsig.decl, p.name, idx_params[0], sp)
                excl.add(a.id)
            else:
                names_of(a)
        shared |= frozen_names - excl
        if any(a.id in excl for p, a in zip(tsig.params, bound) if p.conv != "mut" and isinstance(a, A.Name)):
            raise err(sp, "a parallel task reads a list that the tasks write")
        what = f"parallel tasks `{tsig.name}(...)`"
        self.check_footprint(excl, shared, ctx, sp, what)
        cid = ctx.fresh("par")
        loop = replace(s, body=[A.ExprStmt(body[0].span, task)])
        self.coros[cid] = ("()", tsig)
        self.coro_depth[cid] = ctx.block_depth
        self.par_loops[cid] = loop
        self.keepalive[cid] = excl | {x for x in frozen_names - excl
                                      if not self.is_copy_type(ctx.lookup(x).type)}  # type: ignore[union-attr]
        ctx.pending[cid] = (excl, shared, what)
        self.groups[gv.rust].append(cid)
        return True

    def check_partitioned(self, d: A.FuncDef, p: str, idx: str, sp: Span) -> None:
        """Executable uses of list parameter `p` in `d` are only `p[idx]` (read or write) and `len(p)`, and the
        index parameter is never reassigned."""
        def bad(msg: str) -> TranslateError:
            return err(sp, f"parallel task `{d.name}`: {msg} (each task may only touch `{p}[{idx}]`)")

        def walk(x: object) -> None:
            if isinstance(x, A.SpecStmt):
                return  # specs have no run-time effect
            if isinstance(x, A.Subscript) and isinstance(x.value, A.Name) and x.value.id == p:
                if len(x.index) != 1 or not (isinstance(x.index[0], A.Name) and x.index[0].id == idx):
                    raise bad(f"`{p}` is indexed by something other than `{idx}`")
                return
            if isinstance(x, A.Call) and isinstance(x.func, A.Name) and x.func.id == "len" and len(x.args) == 1 \
                    and isinstance(x.args[0], A.Name) and x.args[0].id == p:
                return  # the length is unchanged by every task
            if isinstance(x, A.Name) and x.id == p:
                raise bad(f"`{p}` is used other than as `{p}[{idx}]`")
            if isinstance(x, (A.Assign, A.AugAssign)):
                t = x.target
                if isinstance(t, A.Name) and t.id == idx:
                    raise bad(f"the index `{idx}` is reassigned")
            if isinstance(x, (A.VarDecl,)) and x.name == idx:
                raise bad(f"the index `{idx}` is redeclared")
            if isinstance(x, (A.Expr, A.Stmt)):
                for val in vars(x).values():
                    for y in (val if isinstance(val, list) else [val]):
                        if isinstance(y, tuple):
                            for z in y:
                                walk(z)
                        else:
                            walk(y)
        for st in d.body:
            walk(st)

    def no_pending_exit(self, ctx: Ctx, sp: Span, what: str) -> None:
        """Leaving early with a pending task would let it outlive the data it borrows (Mojo aborts on an
        unjoined task); coroutines must be awaited anyway."""
        if ctx.pending and not ctx.in_spec:
            other = next(iter(ctx.pending.values()))[2]
            raise err(sp, f"{what} while {other} is still pending (await/join it first)")

    def task_api(self, name: str, e: A.Call, ctx: Ctx) -> tuple[str, RType]:
        """Private std.runtime._asyncrt: `create_task(coro)` and `TaskGroup()`."""
        sp = e.span
        if name == "TaskGroup":
            if e.args or e.kwargs:
                raise err(sp, "TaskGroup() takes no arguments")
            gid = ctx.fresh("tg")
            self.groups[gid] = []
            return gid, RType("taskgroup", gid)
        if len(e.args) != 1 or e.kwargs:
            raise err(sp, "create_task(coroutine) takes one coroutine")
        cid = self.coroutine_arg(e.args[0], ctx, sp)
        _, csig = self.coros[cid]
        excl, shared, _ = ctx.pending[cid]
        ctx.pending[cid] = (excl, shared, f"task `{csig.name}(...)`")
        return cid, RType("task", cid, (csig.ret,))

    def coroutine_arg(self, a: A.Expr, ctx: Ctx, sp: Span) -> str:
        """A coroutine handed to the task API: a fresh call or a coroutine variable (moved with `^`)."""
        a0 = a.value if isinstance(a, A.Transfer) else a
        ctx.allow_coro += 1
        try:
            code, t = self.expr(a0, ctx)
        finally:
            ctx.allow_coro -= 1
        if t.kind != "coro":
            raise err(sp, f"expected a coroutine, got {t}")
        if isinstance(a0, A.Name):
            v = ctx.lookup(a0.id)
            assert v is not None
            v.conv = "moved"  # ownership went to the task
        return code

    def taskgroup_method(self, f: A.Attribute, var: Var, e: A.Call, ctx: Ctx) -> tuple[str, RType]:
        sp = e.span
        if f.attr == "create_task" and len(e.args) == 1 and not e.kwargs:
            cid = self.coroutine_arg(e.args[0], ctx, sp)
            _, csig = self.coros[cid]
            if csig.ret != UNIT:
                raise err(sp, "TaskGroup tasks must return None")
            if self.coro_depth[cid] != ctx.block_depth:
                raise err(sp, "create the task in the block that waits for the group")
            excl, shared, _ = ctx.pending[cid]
            ctx.pending[cid] = (excl, shared, f"task `{csig.name}(...)`")
            self.groups[var.rust].append(cid)
            return "()", UNIT
        if f.attr == "wait" and not e.args and not e.kwargs:
            assert isinstance(f.value, A.Name)
            return self.join(f.value, ctx, sp, "wait")
        raise err(sp, f"TaskGroup.{f.attr} is not modeled")

    @staticmethod
    def _is_temp(a: A.Expr) -> bool:
        return isinstance(a, (A.Call, A.ListLit, A.TupleLit, A.NoneLit, A.DictLit, A.InitList, A.SetLit))

    def construct(self, info: StructInfo, e: A.Call, ctx: Ctx) -> tuple[str, RType]:
        if not e.args and len(e.kwargs) == 1 and e.kwargs[0][0] == "copy" \
                and not any(any(p.name == "copy" for p in sig.params) for sig in info.inits):
            # `T(copy=x)`: the copy initializer, synthesized or field-wise (which is not translated as a method,
            # signatures.fieldwise_copy_move_init): the same as `x.copy()`
            v = e.kwargs[0][1]
            return self.expr(A.Call(e.span, A.Attribute(e.span, v, "copy"), []), ctx)
        if info.inits:
            if ctx.in_spec:
                raise err(e.span, f"`{info.name}(...)` with a custom __init__ in a spec")
            if info.fieldwise_init:
                # @fieldwise_init next to custom initializers: the field-wise one is there too (used when no
                # custom one takes these arguments)
                try:
                    sig = self.pick(info.inits, e.args, e.kwargs, ctx, e.span)
                    if not self.trial_args(sig, self.bind_args(sig, e.args, e.kwargs, e.span), ctx):
                        sig = None
                except TranslateError:
                    sig = None
                if sig is not None:
                    return self.user_call(sig, e.args, e.kwargs, ctx, e.span)
                return self.fieldwise_construct(info, e, ctx)
            return self.user_call(self.pick(info.inits, e.args, e.kwargs, ctx, e.span), e.args, e.kwargs, ctx, e.span)
        return self.fieldwise_construct(info, e, ctx)

    def fieldwise_construct(self, info: StructInfo, e: A.Call, ctx: Ctx) -> tuple[str, RType]:
        if not info.fieldwise_init:
            raise err(e.span, f"`{info.name}` has no initializer (add @fieldwise_init or __init__)")
        names = [n for n, _ in info.fields]
        given: dict[str, A.Expr] = {}
        if len(e.args) > len(names):
            raise err(e.span, f"`{info.name}(...)` takes {len(names)} arguments")
        for n, a in zip(names, e.args):
            given[n] = a
        for k, v in e.kwargs:
            if k not in names or k in given:
                raise err(e.span, f"bad field argument `{k}`")
            given[k] = v
        if set(given) != set(names):
            raise err(e.span, f"`{info.name}(...)` needs all fields: {', '.join(names)}")
        parts = []
        for n, ft in info.fields:
            code, t = self.expr(given[n], ctx, want=ft, consume=True)
            if t != ft and not (ctx.in_spec and t.is_integral and ft.is_integral):
                raise err(given[n].span, f"field `{n}` expects {ft}, got {t}")
            if ctx.in_spec and ft.is_int and t.is_spec_int:
                code = f"({code}) as {ft.rust()}"
            parts.append(f"{rname(n)}: {code}")
        return f"{rname(info.name)} {{ {', '.join(parts)} }}", RType("struct", info.name)

    def cast(self, name: str, e: A.Call, ctx: Ctx) -> tuple[str, RType]:
        """`UInt8(x)` and friends: Mojo wraps modulo 2^bits (P20)."""
        dst = int_type(name)
        if not e.args and not e.kwargs:
            return self.int_lit(0, dst, ctx, e.span)  # `UInt32()` is zero
        if len(e.args) != 1 or e.kwargs:
            raise err(e.span, f"{name}() takes one argument")
        a = e.args[0]
        info = dst.int_info
        try:
            v = self.const_eval(a)
            wrapped = v % (1 << info.bits)
            if info.signed and wrapped >= 1 << (info.bits - 1):
                wrapped -= 1 << info.bits
            return self.int_lit(wrapped, dst, ctx, e.span)
        except TranslateError:
            pass
        if ctx.in_spec and ctx.bv and isinstance(a, A.BinOp) and a.op in BIN_ARITH:
            l, lt, r, rt = self.bv_operands(a, ctx, dst)
            if lt == rt == dst:
                # Mojo's wrapping arithmetic at this width: Verus's bit-vector add/sub/mul. (Outside bit-vector
                # mode Verus specifies these only without overflow, so plain specs keep the exact wrap_* model.)
                return f"vstd::prelude::{ {'+': 'add', '-': 'sub', '*': 'mul'}[a.op] }({l}, {r})", dst
        if ctx.in_spec and ctx.bv:
            code, t = self.expr(a, ctx)
            if t.is_integral:
                return f"({code} as {info.rust})", dst  # integer casts truncate (as in Mojo)
        pt0 = self.peek_type(a, ctx)
        if pt0 is not None and pt0.kind == "struct" and pt0.name in self.structs \
                and "__int__" in self.structs[pt0.name].methods:
            # `Int8(s)` of an Intable struct: `s.__int__()`, then the integer conversion
            inner = A.Call(e.span, A.Attribute(e.span, a, "__int__"), [])
            return self.cast(name, replace(e, args=[inner]), ctx) if name != "Int" else self.expr(inner, ctx)
        code, t = self.expr(a, ctx)
        if t.kind in ("string", "sstr") and name == "Int":
            return self.atol_call(code, t, ctx, e.span)  # `Int(s)` is `atol(s)`
        if t.kind == "float":
            if ctx.in_spec or info.bits > 64:
                raise err(e.span, f"{name}() of a float in a specification or to 128 bits")
            return f"mojo_f2i_{t.rust()}_{info.rust}({code})", dst  # NaN / out of range: undefined in Mojo
        if t == BOOL:
            if ctx.in_spec:
                return f"(if {code} {{ 1int }} else {{ 0int }})", SPECINT
            return f"(if {code} {{ 1{info.rust} }} else {{ 0{info.rust} }})", dst
        if not t.is_integral:
            raise err(e.span, f"{name}() of {t}")
        if ctx.in_spec:
            src_t = t
            if isinstance(a, A.Name):  # spec reads give `int`: use the variable's declared type
                v = ctx.lookup(a.id)
                if v is not None and v.type.kind == "int":
                    src_t = v.type
            si, di = (src_t.int_info if src_t.kind == "int" else None), info
            if si is not None and re.fullmatch(r"\(*[A-Za-z_]\w*( as int)?\)*", code) and (si.signed, di.signed) != (True, False) \
                    and si.bits + (1 if di.signed and not si.signed else 0) <= di.bits:
                # a variable of a type whose range is inside dst's: the conversion is the identity, and writing
                # it as `wrap(x)` would leave Z3 to prove that (it cannot relate `wrap_i64(j as int)` to j)
                return (code if code.endswith(" as int)") or code.endswith(" as int") else f"({code} as int)"), SPECINT
            return f"{_spec_wrap(dst)}({code})", SPECINT  # wrapping an in-range value is the identity
        if t.int_info.rust == info.rust:
            return code, dst
        return f"mojo_cast_{t.int_info.rust}_{info.rust}({code})", dst

    def builtin(self, e: A.Call, ctx: Ctx, want: Optional[RType]) -> tuple[str, RType]:
        name = e.func.id  # type: ignore[union-attr]
        if e.kwargs:
            raise err(e.span, f"`{name}` keyword arguments")
        if name == "len":
            if len(e.args) != 1:
                raise err(e.span, "len() takes one argument")
            lt_ = self.peek_type(e.args[0], ctx) if self.keyed_types and not ctx.in_spec else None
            if lt_ is not None and lt_.kind in ("kdict", "kset"):
                lc_, _ = self.expr(e.args[0], ctx)
                return f"{lc_}.len()", INT
            if self.cells_fields and isinstance(e.args[0], A.Attribute) and e.args[0].attr in self.cells_fields:
                return self.cells_op("len", A.Call(e.span, A.Name(e.span, "m2v_cells_len"), [e.args[0]]), ctx)
            if self.keyed_types and ctx.in_spec:
                st_ = self.peek_type(e.args[0], ctx)
                if st_ is not None and st_.kind in ("kdict", "kset") and self.keyed_verified(st_):
                    lc_, _ = self.expr(e.args[0], ctx)
                    return f"{lc_}.size()", SPECINT
            if not ctx.in_spec and self.raw_hooks:
                rt_ = self.peek_type(e.args[0], ctx)
                if rt_ is not None and rt_.kind == "raw" and rt_.name.endswith("span"):
                    lc_, _ = self.expr(e.args[0], ctx)
                    return f"m2v_raw_len::<{rt_.args[0].rust()}>({lc_}, {self.heap(rt_.args[0], False, ctx)})", INT
            if isinstance(e.args[0], A.Name) and ctx.lookup(e.args[0].id) is None \
                    and isinstance(self.tenv.get(e.args[0].id), tuple):
                return self.int_lit(len(self.tenv[e.args[0].id]), want, ctx, e.span)  # a parameter pack's size
            if not ctx.in_spec and self.is_span_expr(e.args[0], ctx):
                r = self.span_of(e.args[0], ctx)
                assert r is not None
                return r.len, INT
            ab = self.as_bytes_base(e.args[0], ctx)
            if ab is not None:
                return (f"({ab[0]}.len() as int)", SPECINT) if ctx.in_spec else (f"{ab[0]}.byte_length()", INT)
            a0_ = e.args[0]
            if isinstance(a0_, A.Call) and isinstance(a0_.func, A.Attribute) and not a0_.args and not a0_.kwargs \
                    and a0_.func.attr in ("codepoints", "graphemes"):
                st_ = self.peek_type(a0_.func.value, ctx)
                if st_ is not None and st_.kind in ("string", "sstr"):
                    # `len(s.codepoints())` / `len(s.graphemes())`: the counts
                    m_ = "count_codepoints" if a0_.func.attr == "codepoints" else "count_graphemes"
                    return self.expr(A.Call(e.span, A.Attribute(e.span, a0_.func.value, m_), []), ctx, want)
            pt = self.peek_type(e.args[0], ctx)
            if pt is not None and pt.kind == "struct" and "__len__" in self.structs[pt.name].methods:
                return self.expr(A.Call(e.span, A.Attribute(e.span, e.args[0], "__len__"), []), ctx, want)  # Sized
            code, t = self.expr(e.args[0], ctx)
            if t.kind in ("string", "sstr"):
                raise err(e.span, "len() of a String is ambiguous in Mojo: use byte_length() or count_codepoints()")
            if t.kind == "region":
                return (f"({code}@.len() as int)", SPECINT) if ctx.in_spec else (f"{code}.count()", INT)
            if t.kind == "seq":
                return f"({code}.len() as int)", SPECINT
            if t.kind == "list":
                # A Mojo List's length is an Int (P5; trusted modeling fact in the prelude).
                return f"mojo_vec_len(&{code})", INT
            if t.kind in ("array", "simd"):
                return f"{t.name}i64", INT
            if t.kind in ("dict", "set"):
                return f"({code}.len() as i64)", INT
            if t.kind in ("map", "sset"):
                return f"({code}.len() as int)", SPECINT
            if t.kind == "tuple":
                return (f"{len(t.args)}int", SPECINT) if ctx.in_spec else (f"{len(t.args)}i64", INT)  # its arity
            raise err(e.span, f"len() of {t}")
        if name in ("any", "all") and len(e.args) == 1 and not ctx.in_spec:
            code, t = self.expr(e.args[0], ctx)
            if t.kind != "list" or t.args[0] != BOOL:
                raise err(e.span, f"{name}() of {t} (a List[Bool] is modeled)")
            return f"mojo_vec_{name}_bool(&{code})", BOOL
        if name in ("min", "max"):
            if len(e.args) != 2:
                raise err(e.span, f"{name}() with {len(e.args)} arguments (phase 3)")
            nw = want if want is None or want.is_integral else None  # `o: Optional[Int] = min(a, b)` wraps after
            a, ta = self.expr(e.args[0], ctx, nw)
            b, tb = self.expr(e.args[1], ctx, ta)
            if ta != tb and not ctx.in_spec:
                raise err(e.span, f"{name}() of {ta} and {tb}")
            op = "<=" if name == "min" else ">="
            if ctx.in_spec:
                if not (ta.is_integral and tb.is_integral):
                    raise err(e.span, f"{name}() of {ta} in a specification (integers are modeled)")
                return f"{name}_int({a}, {b})", SPECINT
            ta_, tb_ = ctx.fresh("a"), ctx.fresh("b")
            def pick(x: str, y: str, et: RType) -> str:
                if et == BOOL:  # False < True: max is `or`, min is `and` (Verus has no `>=` on Bool)
                    return f"({x} {'||' if name == 'max' else '&&'} {y})"
                return f"if {x} {op} {y} {{ {x} }} else {{ {y} }}"

            if ta.kind == "simd" and (ta.args[0].is_int or ta.args[0] == BOOL):
                # lane by lane (Mojo's SIMD min/max); Rust's `>=` on arrays would compare lexicographically
                lanes = ", ".join(pick(f"{ta_}[{k}]", f"{tb_}[{k}]", ta.args[0]) for k in range(int(ta.name)))
                return f"{{ let {ta_} = {a}; let {tb_} = {b}; [{lanes}] }}", ta
            if not (ta.is_int or ta == BOOL):
                raise err(e.span, f"{name}() of {ta} (integers, Bool and their SIMD vectors are modeled)")
            return f"{{ let {ta_} = {a}; let {tb_} = {b}; {pick(ta_, tb_, ta)} }}", ta
        if name == "abs":
            if len(e.args) != 1:
                raise err(e.span, "abs() takes one argument")
            a, t = self.expr(e.args[0], ctx, want if want is None or want.is_integral else None)
            if ctx.in_spec:
                return f"abs_int({a})", SPECINT
            if t.is_int and not t.int_info.signed:
                return a, t  # abs of an unsigned value is the value
            if t.kind == "float":
                return f"mojo_fabs_{t.rust()}({a})", t
            tmp = ctx.fresh("x")
            # Mojo's abs(MIN) is MIN (it wraps): an overflow obligation in strict code, wrapping under @wrapping
            neg = f"mojo_wrapping_neg_{t.rust()}({tmp})" if ctx.wrapping and t.is_int else f"-{tmp}"
            return f"{{ let {tmp} = {a}; if {tmp} < 0 {{ {neg} }} else {{ {tmp} }} }}", t
        raise err(e.span, f"builtin `{name}`")

    def spec_builtin(self, e: A.Call, ctx: Ctx) -> Optional[tuple[str, RType]]:
        f = e.func
        assert isinstance(f, A.Name)
        n = f.id
        if n in self.fns or n in self.generic_fns:
            return None  # a user function of that name (`map`, `filter`, ...) is the user's
        if n == "start" and len(e.args) == 1 and ctx.lookup(n) is None:
            pt_ = self.peek_type(e.args[0], ctx)
            if pt_ is not None and pt_.kind == "raw":
                pc_, _ = self.expr(e.args[0], ctx)
                return f"({pc_}.off == 0)", BOOL  # p is the start of its block (what `dealloc` needs)
        if n in ("live", "cells", "init") and e.args and ctx.lookup(n) is None and len(e.args) <= (2 if n == "init" else 1):
            pt_ = self.peek_type(e.args[0], ctx)
            if pt_ is not None and pt_.kind == "raw":
                # untracked memory in specifications: the block is allocated / cells to its end / cell k holds a value
                pc_, _ = self.expr(e.args[0], ctx)
                h = self.heap_spec(self.raw_base(pt_), ctx, e.span)
                if n == "live":
                    # points into an allocated block (a run-time block is a Vec: its length fits in i64)
                    return f"({h}.live({pc_}) && 0 <= {pc_}.off && {h}.len({pc_}) <= i64::MAX)", BOOL
                if n == "cells":
                    return f"{h}.cells({pc_})", SPECINT
                kc_ = self.spec_coerce(e.args[1], ctx, SPECINT) if len(e.args) == 2 else "0int"
                return f"{h}.init({pc_}, {kc_})", BOOL
        if n == "unchanged_except" and len(e.args) == 2 and ctx.lookup(n) is None:
            base, pt, rv = self.ptr_expr(e.args[0], ctx)
            if rv.conv != "mut" or ctx.spec_clause != "ensures":
                raise err(e.span, "unchanged_except(p, n) is an @ensures of a function with a mutable pointer argument")
            cnt, _ = self.expr(e.args[1], ctx)
            return f"region_unchanged_except(old({rv.rust})@, final({rv.rust})@, {base}, {cnt})", BOOL
        if n in ("valid", "initialized") and len(e.args) == 2 and ctx.lookup(n) is None:
            base, pt, rv = self.ptr_expr(e.args[0], ctx)
            cnt, _ = self.expr(e.args[1], ctx)
            fn = "region_valid" if n == "valid" else "region_init"
            return f"{fn}({self.region_code(rv, ctx)}, {base}, {cnt})", BOOL
        if n == "old" and len(e.args) == 1 and not isinstance(e.args[0], A.Name):
            # old(p[unsafe_offset=k]) and other expressions: evaluated in the entry state
            if ctx.spec_clause not in OLD_CLAUSES:
                raise err(e.span, "old() is only meaningful in @ensures, body proofs, invariants and decreases")
            saved = ctx.spec_clause
            ctx.spec_clause = "ensures_old"
            try:
                return self.expr(e.args[0], ctx)
            finally:
                ctx.spec_clause = saved
        if n == "old" and ctx.spec_clause == "requires" and len(e.args) == 1:
            return self.expr(e.args[0], ctx)  # a precondition sees the entry state: `old(x)` is `x` (Verus style)
        if n == "old":
            if len(e.args) != 1 or not isinstance(e.args[0], A.Name):
                raise err(e.span, "old() takes an argument name")
            v = ctx.lookup(e.args[0].id)
            if v is not None and v.span is not None and ctx.spec_clause in OLD_CLAUSES:
                saved = ctx.spec_clause
                ctx.spec_clause = "ensures_old"
                try:
                    return self.span_view(v.span, ctx, e.span), seq_of(v.span.et)  # the window's entry contents
                finally:
                    ctx.spec_clause = saved
            if v is None or v.conv != "mut":
                raise err(e.span, "old() applies to `mut` arguments")
            if ctx.spec_clause not in OLD_CLAUSES:
                raise err(e.span, "old() is only meaningful in @ensures, body proofs, invariants and decreases")
            deref = v.type.trivial or v.type.kind in ("struct", "variant", "tuple", "optional")
            code = (f"(*old({v.rust}))" if not v.type.trivial else f"*old({v.rust})") if deref else f"old({v.rust})"
            if v.type.is_int:
                return f"({code} as int)", SPECINT
            if v.type.kind in ("list", "array", "simd"):
                return f"{code}@", seq_of(v.type.args[0])
            return code, v.type
        if n in ("implies", "iff"):
            if len(e.args) != 2:
                raise err(e.span, f"{n}() takes two arguments")
            a, b = self.cond(e.args[0], ctx), self.cond(e.args[1], ctx)
            return f"({a} {'==>' if n == 'implies' else '<==>'} {b})", BOOL
        if n == "choose" and ctx.lookup(n) is None:
            # `choose(T, lambda x: P)`: some x satisfying P (Verus's `choose|x: T| P`; arbitrary if none does)
            if len(e.args) != 2 or not isinstance(e.args[1], A.Lambda) or not isinstance(e.args[0], A.Name):
                raise err(e.span, "choose(Type, lambda x: body)")
            qt = self.resolve_type(A.TypeRef(e.args[0].id, [], e.args[0].span), spec_fn=True)
            names = [pn for pn, _ in e.args[1].params]
            ctx.scopes.append({pn: Var(rname(pn), qt, "bound") for pn in names})
            try:
                body = self.cond(e.args[1].body, ctx)
            finally:
                ctx.scopes.pop()
            code = f"(choose|{', '.join(f'{rname(pn)}: {qt.rust()}' for pn in names)}| {body})"
            if len(names) > 1:
                return code, tuple_of([qt] * len(names))  # several binders choose a tuple
            if qt.is_int and not ctx.bv:
                return f"({code} as int)", SPECINT
            return code, qt
        if n in ("forall", "exists"):
            if len(e.args) != 2 or not isinstance(e.args[1], A.Lambda):
                raise err(e.span, f"{n}(Type, lambda x: body)")
            ty = e.args[0]
            if not isinstance(ty, A.Name):
                raise err(e.span, "quantifier type must be a type name")
            qt = self.resolve_type(A.TypeRef(ty.id, [], ty.span), spec_fn=True)
            lam = e.args[1]
            binders = []
            scope: dict[str, Var] = {}
            for pname, _ in lam.params:
                binders.append(f"{rname(pname)}: {qt.rust()}")
                scope[pname] = Var(rname(pname), qt, "bound")
            ctx.scopes.append(scope)
            body = self.cond(self._auto_pow_trigger(lam.body, {p for p, _ in lam.params}), ctx)
            ctx.scopes.pop()
            return f"({n}|{', '.join(binders)}| {body})", BOOL
        if n in ("filter", "map") and len(e.args) == 2 and isinstance(e.args[1], A.Lambda) \
                and len(e.args[1].params) == 1 and ctx.lookup(n) is None:
            seq, st = self.expr(e.args[0], ctx)
            if st.kind != "seq":
                raise err(e.span, f"{n}() over {st} (a List/Array in a spec)")
            et = st.args[0]
            pname = e.args[1].params[0][0]
            ctx.scopes.append({pname: Var(rname(pname), et, "bound")})
            try:
                if n == "filter":
                    body = self.cond(e.args[1].body, ctx)
                    rt_ = st
                else:
                    lb = e.args[1].body
                    body, bt = self.expr(lb, ctx)
                    if isinstance(lb, A.Call) and isinstance(lb.func, A.Name) and lb.func.id in INT_TYPES \
                            and bt.is_integral:
                        tt = int_type(lb.func.id)  # `map(xs, lambda u: Int(u))`: elements of the cast's type
                        body, bt = self.spec_coerce(lb, ctx, tt), tt
                    elif et.is_int and bt.is_integral:
                        body, bt = f"({body}) as {et.rust()}", et  # map() keeps the element type
                    rt_ = seq_of(bt)
            finally:
                ctx.scopes.pop()
            b = f"|{rname(pname)}: {et.rust()}| {body}"
            return (f"{seq}.filter({b})" if n == "filter" else f"{seq}.map_values({b})"), rt_
        if n == "trigger":
            if len(e.args) != 1:
                raise err(e.span, "trigger() takes one expression")
            code, t = self.expr(e.args[0], ctx)
            return f"(#[trigger] {code})", t  # parenthesized: a method call or comparison may follow
        return None
