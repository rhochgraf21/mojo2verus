"""Emitter mixin: Monomorphization: comptime parameters, traits and conformance."""

from __future__ import annotations

import re
from dataclasses import replace
from typing import Optional, Union

from .. import apilog, ast as A
from ..host import HostUnknown, TARGET_METHODS, host_query
from ..parse import Span
from ..types import BOOL, ERROR, INT, INT_TYPES, SPECINT, SPECNAT, SSTR, STRING, UNIT, RType, int_type, list_of
from .common import (Binding, Ctx, FloatConst, FnRef, FnSig, GenFnRef, LocalExprConst, NEVER, ParamInfo, SimdConst,
                     StrConst, StructInfo, TranslateError, TypedInt, binding_key, err, rname)


class MonoMixin:
    # ------------------------------------------------------------- monomorphization

    def typeref_expr(self, t: A.TypeRef) -> A.Expr:
        """A type argument as an expression (for substitution into an alias's value)."""
        if t.name == "<expr>" and t.expr is not None:
            return t.expr
        base: A.Expr = A.Name(t.span, t.name)
        if t.name.lstrip("-").isdigit():
            return A.IntLit(t.span, int(t.name))
        return A.Subscript(t.span, base, [self.typeref_expr(a) for a in t.args]) if t.args else base

    def type_from_expr(self, e: A.Expr) -> A.TypeRef:
        if isinstance(e, A.KwArg):
            e = e.value
        if self.uses_reflect and isinstance(e, (A.Subscript, A.Attribute)):
            rt = self.reflect_type(e, self.cur)
            if rt is not None:
                nm = f"m2v_reflect_t{len(self.tenv)}"
                self.tenv = {**self.tenv, nm: rt}  # (a fresh name bound to the field's type)
                return A.TypeRef(nm, [], e.span)
        if isinstance(e, A.Name):
            return A.TypeRef(e.id, [], e.span)
        if isinstance(e, A.Attribute) and isinstance(e.value, A.Name):
            return A.TypeRef(f"{e.value.id}.{e.attr}", [], e.span)
        if isinstance(e, A.Subscript) and isinstance(e.value, A.Name):
            return A.TypeRef(e.value.id, [self.type_from_expr(i) for i in e.index], e.span)
        if isinstance(e, A.IntLit):
            return A.TypeRef(str(e.value), [], e.span)
        if isinstance(e, A.BoolLit):
            return A.TypeRef("True" if e.value else "False", [], e.span)
        if isinstance(e, A.Call) and isinstance(e.func, A.Name) and e.func.id == "type_of" and len(e.args) == 1:
            return A.TypeRef("type_of", [], e.span, expr=e.args[0])  # `make_default[type_of(x)]()`
        if isinstance(e, (A.BinOp, A.UnaryOp, A.Call, A.IfExp, A.Compare, A.BoolOp, A.StrLit, A.ImplicitMember,
                          A.Lambda)):
            return A.TypeRef("<expr>", [], e.span, expr=e)  # a parameter value expression
        raise err(e.span, "expected a type")

    def bind_meta(self, mp: A.MetaParam, arg: Union[A.Expr, A.TypeRef], ctx: Optional[Ctx], sp: Span) -> Binding:
        kind = mp.kind
        if kind.name in self.type_aliases and self.type_aliases[kind.name].name == "m2v_genfn":
            gname = arg.id if isinstance(arg, A.Name) else arg.name if isinstance(arg, A.TypeRef) and not arg.args else None
            if gname is None or gname not in self.generic_fns:
                raise err(sp, f"`{mp.name}` needs a generic function")
            return GenFnRef(gname)
        kb = self.tenv.get(kind.name) if not kind.args else None
        if isinstance(kb, RType) and (kb.is_int or kb == BOOL):
            # `threshold: T` with T bound to an integer type: a value of that type (checked against its range)
            v = self.bind_meta(replace(mp, kind=A.TypeRef("Bool" if kb == BOOL else "Int", [], sp)), arg, ctx, sp)
            if kb.is_int and not isinstance(v, bool) and not kb.int_info.min <= v <= kb.int_info.max:
                raise err(sp, f"`{mp.name}` = {v} is out of range for {kb}")
            return v
        if kind.name in ("Int", "Bool") or kind.name in INT_TYPES:
            e = arg if isinstance(arg, A.Expr) else (arg.expr if isinstance(arg, A.TypeRef) and arg.name == "<expr>"
                                                     else None)
            if e is None:
                if isinstance(arg, A.TypeRef) and arg.name.lstrip("-").isdigit():
                    return int(arg.name)
                if isinstance(arg, A.TypeRef) and arg.name in ("True", "False"):
                    return arg.name == "True"
                if isinstance(arg, A.TypeRef) and not arg.args and arg.name.isidentifier():
                    e = A.Name(sp, arg.name)  # a bound compile-time parameter (`Fudge[n]` inside a generic body)
                elif isinstance(arg, A.TypeRef) and not arg.args and "." in arg.name \
                        and all(x.isidentifier() for x in arg.name.split(".", 1)):
                    b0, a0 = arg.name.split(".", 1)
                    e = A.Attribute(sp, A.Name(sp, b0), a0)  # `Self.default_size`: a comptime member
            if e is None:
                raise err(sp, f"`{mp.name}` needs a compile-time value")
            v = self.const_eval(e)
            if kind.name == "Bool" and not isinstance(v, bool):
                raise err(sp, f"`{mp.name}` needs a Bool")
            if kind.name != "Bool" and isinstance(v, bool):
                raise err(sp, f"`{mp.name}` needs an integer")
            return v
        if kind.name in ("Scalar", "Float64", "Float32") or (kind.name == "SIMD" and len(kind.args) == 2
                                                              and kind.args[1].name == "1"):
            try:
                kt = self.resolve_type(kind)
            except TranslateError:
                kt = None
            if kt is not None and kt.kind == "float":
                # a float value parameter: `Float64(2.2)` or a float literal
                e = arg if isinstance(arg, A.Expr) else (arg.expr if isinstance(arg, A.TypeRef) and arg.name == "<expr>"
                                                         else None)
                if isinstance(e, A.Call) and isinstance(e.func, A.Name) and e.func.id in ("Float64", "Float32") \
                        and len(e.args) == 1 and not e.kwargs:
                    e = e.args[0]
                if isinstance(e, (A.FloatLit, A.IntLit)):
                    return FloatConst(e.text if isinstance(e, A.FloatLit) else str(e.value), kt)
                raise err(sp, f"`{mp.name}` needs a float literal")
            if kt is not None and kt.is_int:
                # an integer scalar value parameter (`Int32(7)`): as `threshold: T` with T an integer type
                e = arg if isinstance(arg, A.Expr) else (arg.expr if isinstance(arg, A.TypeRef) and arg.name == "<expr>"
                                                         else None)
                if isinstance(e, A.Call) and isinstance(e.func, A.Name) and e.func.id == kt.name \
                        and len(e.args) == 1 and not e.kwargs and not e.params:
                    arg = e.args[0]
                v = self.bind_meta(replace(mp, kind=A.TypeRef("Int", [], sp)), arg, ctx, sp)
                if isinstance(v, bool) or not kt.int_info.min <= v <= kt.int_info.max:
                    raise err(sp, f"`{mp.name}` = {v} is out of range for {kt}")
                return TypedInt(v, kt)
        if kind.name == "SIMD" and len(kind.args) == 2:
            kt = self.resolve_type(kind)
            e = arg if isinstance(arg, A.Expr) else (arg.expr if isinstance(arg, A.TypeRef) and arg.name == "<expr>"
                                                     else None)
            if kt.kind == "simd" and (kt.args[0].is_int or kt.args[0] == BOOL) and e is not None and ctx is not None \
                    and not ctx.in_spec:
                saved_pre, saved_tmp = list(ctx.pre), ctx.tmp
                try:
                    code, t = self.expr(e, ctx, kt)
                    added = ctx.pre[len(saved_pre):]
                finally:
                    ctx.pre, ctx.tmp = saved_pre, saved_tmp
                words = re.findall(r"[A-Za-z_][A-Za-z_0-9]*", code)
                if t == kt and not added and all(re.fullmatch(r"[iu](8|16|32|64|128)|true|false", w) for w in words):
                    return SimdConst(code, kt)  # a vector of literals: the same value wherever it is used
            raise err(sp, f"`{mp.name}` needs a vector of integer or Bool literals")
        if kind.name in ("String", "StaticString", "StringLiteral") and not kind.args:
            e = arg if isinstance(arg, A.Expr) else (arg.expr if isinstance(arg, A.TypeRef) and arg.name == "<expr>"
                                                     else None)
            if isinstance(arg, A.TypeRef) and arg.name != "<expr>" and not arg.args and arg.name.isidentifier():
                e = A.Name(sp, arg.name)
            if isinstance(arg, A.TypeRef) and not arg.args and len(arg.name) >= 2 and arg.name[0] == arg.name[-1] \
                    and arg.name[0] in "'\"":
                import ast as _pyast
                return StrConst(_pyast.literal_eval(arg.name))  # `MyType["Hello", 3]` in a type annotation
            if isinstance(e, A.StrLit):
                return StrConst(e.value)
            if isinstance(e, A.Name) and isinstance(self.tenv.get(e.id), StrConst):
                return self.tenv[e.id]  # a bound String parameter, passed on
            if isinstance(e, A.Name) and e.id in self.str_consts:
                return StrConst(self.str_consts[e.id])
            raise err(sp, f"`{mp.name}` needs a string literal")
        if kind.name == "InlineLevel" and not kind.args:
            # `@inline(level)`: an optimization hint with no effect on meaning; only the member name is kept
            e = arg.expr if isinstance(arg, A.TypeRef) and arg.name == "<expr>" else arg
            n = e.attr if isinstance(e, (A.Attribute, A.ImplicitMember)) else getattr(e, "name", None) or getattr(e, "id", None)
            if not isinstance(n, str):
                raise err(sp, f"`{mp.name}` needs an InlineLevel member (`.never`, `.always`, `.automatic`)")
            return StrConst("inline:" + n.split(".")[-1])
        if kind.name == "def":
            if isinstance(arg, A.TypeRef) and arg.name == "<expr>" and arg.expr is not None:
                arg = arg.expr  # `Scaled[lambda (x: Int) {} -> Int: x + 1]`
            if not isinstance(arg, A.Expr):
                raise err(sp, f"`{mp.name}` needs a function")
            if ctx is None and isinstance(arg, A.Lambda) and arg.captures in (None, []):
                ctx = Ctx(None, "exec")  # a struct parameter: a lambda without captures needs no enclosing scope
                self.param_lambdas += 1
                ctx.tmp = 100000 * self.param_lambdas  # (its own names: each such lambda is a distinct function)
            return self.fnref_of(arg, kind, ctx, sp)
        if kind.name == "DType":
            # a DType parameter is bound to the scalar type it denotes (`DType.int8` is Int8), so that
            # `Scalar[dtype]` and `SIMD[dtype, n]` resolve through the type environment
            t = arg if isinstance(arg, A.TypeRef) else self.type_from_expr(arg)
            if not t.args and "." in t.name:
                b = self.member_of(*t.name.split(".", 1))
                if isinstance(b, RType):
                    return b  # `Self.dtype` (or `S.dtype`): a bound DType parameter, passed on
            return self.dtype(t)
        t = arg if isinstance(arg, A.TypeRef) else self.type_from_expr(arg)
        rt = self.resolve_type(t)
        self.check_bound(rt, kind, sp)
        return rt

    # builtin traits each kind of value conforms to (Mojo 1.2.0 stdlib); used to decide `conforms_to` in `where`
    BUILTIN_CONFORMANCE = {
        "int": {"AnyType", "Copyable", "ImplicitlyCopyable", "Movable", "Equatable", "Comparable", "Hashable",
                "Writable", "Stringable", "Representable", "Defaultable", "Boolable", "Intable", "Indexer",
                "Absable", "Powable", "Roundable", "Floorable", "CeilDivable", "TrivialRegisterPassable",
                "Deinitable", "KeyElement"},
        "bool": {"AnyType", "Copyable", "ImplicitlyCopyable", "Movable", "Equatable", "Comparable", "Hashable",
                 "Writable", "Stringable", "Representable", "Defaultable", "Boolable", "Intable", "Indexer",
                 "TrivialRegisterPassable", "Deinitable", "KeyElement"},
        # Float64/Float32: SIMD's conformances (std/simd.mojo), plus the implicit ones
        "float": {"AnyType", "Copyable", "ImplicitlyCopyable", "Movable", "Absable", "Boolable", "CeilDivable",
                  "Ceilable", "Comparable", "Defaultable", "DivModable", "Equatable", "Floorable", "Hashable",
                  "Indexer", "Intable", "Powable", "Roundable", "Sized", "TrivialRegisterPassable", "Truncable",
                  "Writable", "Deinitable"},
        "string": {"AnyType", "Copyable", "ImplicitlyCopyable", "Movable", "Equatable", "Comparable", "Hashable", "Writable",
                   "Stringable", "Representable", "Defaultable", "Boolable", "Sized", "Deinitable", "KeyElement"},
    }

    def conforms(self, t: RType, trait: str) -> Optional[bool]:
        """Whether `t` conforms to `trait`, or None when the translator cannot decide (then `where` rejects)."""
        if t.kind == "struct":
            info = self.structs[t.name]
            if trait in info.traits:
                return True
            if trait in ("AnyType", "Movable", "Deinitable"):
                return trait not in info.opted_out
            if trait == "Copyable":
                return info.copyable
            if trait == "ImplicitlyCopyable":
                return info.implicitly_copyable
            return False if trait in self.traits or trait in self.BUILTIN_CONFORMANCE["int"] else None
        if t.kind in ("list", "array", "dict", "set"):
            # the stdlib collections (std/collections/*.mojo): never ImplicitlyCopyable; Array's conformances
            # follow its element type
            if trait == "ImplicitlyCopyable":
                return False
            if t.kind == "array":
                if trait in ("AnyType", "Sized", "Iterable"):
                    return True
                if trait in ("Copyable", "Equatable", "Hashable", "Writable", "Comparable", "Defaultable",
                             "Movable", "Deinitable"):
                    return self.conforms(t.args[0], trait)
            return None
        k = "int" if t.is_int else "bool" if t == BOOL else "string" if t.kind == "string" else \
            "float" if t.kind == "float" else None
        if k is not None:
            return trait in self.BUILTIN_CONFORMANCE[k] or (None if trait not in self.traits else False)
        return None

    def where_holds(self, conds: list[A.Expr], tenv: dict[str, Binding]) -> bool:
        """Evaluate `where` clauses (of a function, or of a conditional conformance) for one instantiation (the compile-time parameters in `tenv`
        on top of the current ones): `conforms_to(T, Trait & ...)`, `and`/`or`/`not`, and compile-time Bool
        expressions over value parameters. Anything else is rejected."""
        saved = self.tenv
        self.tenv = {**saved, **tenv}
        try:
            return all(self._where(c) for c in conds)
        finally:
            self.tenv = saved

    def _where(self, c: A.Expr) -> bool:
        if isinstance(c, A.BoolOp):
            vals = [self._where(v) for v in c.values]
            return all(vals) if c.op == "and" else any(vals)
        if isinstance(c, A.UnaryOp) and c.op == "not":
            return not self._where(c.operand)
        if isinstance(c, A.Call) and isinstance(c.func, A.Name) and c.func.id == "conforms_to" \
                and len(c.args) == 2 and not c.kwargs:
            a0 = c.args[0]
            if isinstance(a0, A.Call) and isinstance(a0.func, A.Name) and a0.func.id == "type_of" \
                    and len(a0.args) == 1 and self.cur is not None:
                t = self.peek_type(a0.args[0], self.cur)  # `conforms_to(type_of(x), Trait)`
                if t is None:
                    raise err(c.span, "type_of(...) of an expression whose type is not known here")
            else:
                t = self.resolve_type(self.type_from_expr(a0))
            def parts(x: A.Expr) -> list[A.TypeRef]:
                if isinstance(x, A.BinOp) and x.op == "&":  # `A & B & C` written as an expression
                    return parts(x.left) + parts(x.right)
                return [self.type_from_expr(x)]
            ps = parts(c.args[1])
            bound = ps[0] if len(ps) == 1 else A.TypeRef("&", ps, c.span)
            rs = [(need, self.conforms(t, need)) for need in self.trait_list(bound)]
            if any(r is False for _, r in rs):
                return False  # one missing trait decides the conjunction
            for need, r in rs:
                if r is None:
                    raise err(c.span, f"cannot decide whether {t} conforms to `{need}` in a `where` clause")
            return True
        v = self.const_eval(c)
        if not isinstance(v, bool):
            raise err(c.span, "a `where` clause must be a compile-time Bool")
        return v

    def _trait_names(self, e: A.Expr) -> Optional[list[str]]:
        """The traits of a composition `A & B & ...` of known trait names (user traits, builtin traits, other
        trait aliases), or None if `e` is not one."""
        if isinstance(e, A.BinOp) and e.op == "&":
            left, right = self._trait_names(e.left), self._trait_names(e.right)
            return left + right if left is not None and right is not None else None
        if isinstance(e, A.Name):
            if e.id in self.trait_aliases:
                return list(self.trait_aliases[e.id])
            if e.id in self.traits or e.id in self.BUILTIN_CONFORMANCE["int"] | self.BUILTIN_CONFORMANCE["string"]:
                return [e.id]
        return None

    def trait_list(self, kind: A.TypeRef) -> list[str]:
        """The trait names of a bound, with trait aliases expanded."""
        out: list[str] = []
        for k in (kind.args if kind.name == "&" else [kind]):
            out += self.trait_aliases.get(k.name, [k.name])
        return out

    def check_bound(self, t: RType, kind: A.TypeRef, sp: Span) -> None:
        needs = self.trait_list(kind)
        if apilog.LOG:
            for need in needs:
                if need not in self.traits:
                    self.apihits.add(apilog.resolve(need, self.import_of.get(need)), "precise")
        for need in needs:
            if need in self.traits:
                if t.kind != "struct" or need not in self.structs[t.name].traits:
                    raise err(sp, f"{t} does not conform to trait `{need}`")
            elif need in ("Copyable", "ImplicitlyCopyable") and t.kind == "struct":
                info = self.structs[t.name]
                if not (info.copyable if need == "Copyable" else info.implicitly_copyable):
                    raise err(sp, f"{t} is not {need}")

    def fnref_of(self, e: A.Expr, kind: Optional[A.TypeRef], ctx: Optional[Ctx], sp: Span) -> FnRef:
        if isinstance(e, A.Lambda) and ctx is not None:
            return self.lambda_ref(e, ctx)
        if isinstance(e, A.Subscript) and isinstance(e.value, A.Name) and ctx is not None and e.kw is None:
            gv = ctx.lookup(e.value.id)
            if gv is not None and gv.conv == "genlambda":
                lam: A.Lambda = getattr(gv, "lam")
                if len(e.index) != len(lam.metaparams):
                    raise err(sp, f"`{e.value.id}` takes {len(lam.metaparams)} compile-time parameter(s)")
                binds = {mp.name: self.bind_meta(mp, self.type_from_expr(a) if not isinstance(a, A.IntLit) else a, ctx, sp)
                         for mp, a in zip(lam.metaparams, e.index)}
                saved_tenv = self.tenv
                self.tenv = {**self.tenv, **binds}
                try:
                    return self.lambda_ref(replace(lam, metaparams=[]), ctx)
                finally:
                    self.tenv = saved_tenv
        if isinstance(e, A.Name):
            if ctx is not None:
                v = ctx.lookup(e.id)
                if v is not None and v.conv == "fnref":
                    return v.fnref  # type: ignore[attr-defined]
            if e.id in self.tenv and isinstance(self.tenv[e.id], FnRef):
                return self.tenv[e.id]  # type: ignore[return-value]
            if e.id in self.fns and len(self.fns[e.id]) == 1:
                return FnRef(self.fns[e.id][0], [], self.fns[e.id][0].rust)
        raise err(sp, "expected a function name, nested function or lambda")

    def instantiate_struct(self, name: str, args: list[A.TypeRef], sp: Optional[Span],
                           kwargs: Optional[dict[str, A.TypeRef]] = None,
                           pre: Optional[dict[str, Binding]] = None) -> str:
        d = self.generic_structs[name]
        pos = [a for a in args if not ("=" in a.name and a.name.split("=", 1)[0].isidentifier())]
        kws = {a.name.split("=", 1)[0]: A.TypeRef(a.name.split("=", 1)[1], [], a.span) for a in args if a not in pos}
        kws.update(kwargs or {})
        if len(pos) > len(d.metaparams) or set(kws) - {mp.name for mp in d.metaparams}:
            raise err(sp or d.span, f"`{name}` takes {len(d.metaparams)} parameters")
        tenv: dict[str, Binding] = {}
        for i, mp in enumerate(d.metaparams):
            if pre and mp.name in pre:
                tenv[mp.name] = pre[mp.name]  # inferred from the constructor's arguments
                continue
            a = pos[i] if i < len(pos) else kws.get(mp.name)
            if a is None and mp.default is not None:
                saved_t = self.tenv
                self.tenv = {**saved_t, **tenv}  # a default may use the parameters before it
                try:
                    tenv[mp.name] = self.bind_meta(mp, mp.default, None, sp or d.span)
                finally:
                    self.tenv = saved_t
                continue
            if a is None:
                raise err(sp or d.span, f"`{name}` takes {len(d.metaparams)} parameters (`{mp.name}` is missing)")
            saved_t = self.tenv
            self.tenv = {**saved_t, **tenv}  # a parameter's type may be an earlier parameter (`fill: T`)
            try:
                tenv[mp.name] = self.bind_meta(mp, a, None, sp or d.span)
            finally:
                self.tenv = saved_t
        inst = name + "__" + "__".join(binding_key(b) for b in tenv.values())
        if inst not in self.structs:
            info = StructInfo(inst, [], "fieldwise_init" in d.decorators, False, False, d)
            self.structs[inst] = info
            try:
                self.fill_struct(info, tenv)
                self.finish_struct(info)
            except BaseException:
                # (never leave a half-built instance behind: a caller that catches the error, such as an overload
                # trial, would otherwise find a struct without its fields)
                del self.structs[inst]
                raise
            self.pending_structs.append(inst)
        return inst

    def infer_struct_params(self, d: A.StructDef, missing: list[A.MetaParam], e: A.Call,
                            ctx: Ctx, candidates: Optional[list[list[A.Param]]] = None) -> dict[str, Binding]:
        """`One(123)`: bind the struct's missing parameters from the argument types of an `__init__` (the first
        one whose parameter types bind every missing parameter)."""
        def unself(t: A.TypeRef) -> A.TypeRef:
            n = t.name[5:] if t.name.startswith("Self.") else t.name
            return replace(t, name=n, args=[unself(a) for a in t.args])
        metas = {mp.name: mp for mp in missing}
        arg_types = []
        for a in e.args:
            saved_pre, saved_tmp, saved_pend = list(ctx.pre), ctx.tmp, dict(ctx.pending)
            try:
                _, at = self.expr(a, ctx)
            except TranslateError:
                at = RType("float", "Float64") if isinstance(a, A.FloatLit) else None  # an untyped float literal
            finally:
                ctx.pre, ctx.tmp, ctx.pending = saved_pre, saved_tmp, saved_pend
            arg_types.append(STRING if at == SSTR else at)
        inits = [[p for p in m.params if p.name != "self"] for m in d.methods if m.name == "__init__"]
        if candidates is not None:
            inits = candidates
        elif "fieldwise_init" in d.decorators:
            inits.append([A.Param(f.name, "var", f.type, None, f.span) for f in d.fields])  # the synthesized init
        kw_types = {}
        for k, a in e.kwargs:
            saved_pre, saved_tmp, saved_pend = list(ctx.pre), ctx.tmp, dict(ctx.pending)
            try:
                kt = self.expr(a, ctx)[1]
            except TranslateError:
                kt = RType("float", "Float64") if isinstance(a, A.FloatLit) else None
            finally:
                ctx.pre, ctx.tmp, ctx.pending = saved_pre, saved_tmp, saved_pend
            kw_types[k] = STRING if kt == SSTR else kt
        for ps in inits:
            if len(ps) == 1 and ps[0].kind == "variadic" and e.args and not e.kwargs and ps[0].type is not None:
                # `Array(1, 2, 3)` of `__init__(out self, *elements: Self.T)`: every argument has type T
                tenv_v: dict[str, Binding] = {}
                try:
                    for at in arg_types:
                        if at is not None:
                            self.unify(unself(ps[0].type), at, metas, tenv_v, e.span)
                except TranslateError:
                    continue
                if all(mp.name in tenv_v for mp in missing):
                    return tenv_v
                continue
            if len(ps) != len(e.args) + len(e.kwargs) or any(p.kind not in ("normal", "posonly", "kwonly") for p in ps):
                continue
            pos_ps, kw_ps = ps[:len(e.args)], {p.name: p for p in ps[len(e.args):]}
            if set(kw_ps) != set(kw_types):
                continue
            tenv: dict[str, Binding] = {}
            try:
                for p, at in list(zip(pos_ps, arg_types)) + [(kw_ps[k], t) for k, t in kw_types.items()]:
                    if p.type is not None and at is not None:
                        self.unify(unself(p.type), at, metas, tenv, e.span)
            except TranslateError:
                continue
            if all(mp.name in tenv for mp in missing):
                for mp in missing:
                    if isinstance(tenv[mp.name], RType):
                        self.check_bound(tenv[mp.name], mp.kind, e.span)
                return tenv
        raise err(e.span, f"`{d.name}` needs its parameters, e.g. `{d.name}[Int](...)` (they cannot be inferred)")

    @staticmethod
    def untrack_ptr_type(t: A.TypeRef) -> A.TypeRef:
        """`Pointer[mut=B, T, _]` as `Pointer[T, (Mut|Immut)UntrackedOrigin]`."""
        elems = [a for a in t.args if not a.name.startswith("mut=") and a.name != "_" and not a.name.endswith("Origin")]
        imm = any(a.name in ("mut=False", "ImmutAnyOrigin", "ImmutExternalOrigin") for a in t.args) or (
            not any(a.name.startswith("mut=") or a.name.startswith("Mut") for a in t.args))
        return A.TypeRef(t.name, elems + [A.TypeRef("ImmutUntrackedOrigin" if imm else "MutUntrackedOrigin", [], t.span)],
                         t.span)

    def raw_instance(self, sig: FnSig, names: list[str], sp: Span) -> FnSig:
        """`sig`'s function with the pointer parameters `names` taking untracked pointers."""
        if sig.owner is not None or sig.decl.metaparams:
            raise err(sp, f"an untracked pointer passed to `{sig.name}` (a method or generic function)")
        key = f"{sig.rust}__raw_{'_'.join(names)}"
        if key in self.instances:
            return self.instances[key]

        d = replace(sig.decl, params=[replace(p, type=self.untrack_ptr_type(p.type)) if p.name in names
                                      and p.type is not None else p for p in sig.decl.params])
        saved = self.tenv
        self.tenv = dict(sig.tenv)
        try:
            nsig = self.signature(d)
        finally:
            self.tenv = saved
        nsig.tenv = dict(sig.tenv)
        nsig.rust = key
        nsig.wrapping = sig.wrapping
        self.instances[key] = nsig
        self.pending_fns.append(nsig)
        return nsig

    def instantiate_fn(self, d: A.FuncDef, tenv: dict[str, Binding], sp: Span) -> FnSig:
        key = d.name + "__" + "__".join(binding_key(tenv[mp.name]) for mp in d.metaparams)
        group = self.generic_fns.get(d.name, [])
        if len(group) > 1:
            key += f"__o{group.index(d)}"
        if key in self.instances:
            return self.instances[key]
        saved = self.tenv
        self.tenv = tenv
        try:
            sig = self.signature(d)
        finally:
            self.tenv = saved
        body_tenv = dict(tenv)
        for mp in d.metaparams:
            if mp.name in sig.fn_params:
                body_tenv[mp.name] = sig.fn_params[mp.name]
        sig.tenv = body_tenv
        sig.rust = rname(key)
        self.instances[key] = sig
        self.pending_fns.append(sig)
        return sig

    def generic_call(self, name: str, e: A.Call, ctx: Ctx) -> tuple[str, RType]:
        """Resolve a call to a generic function: bind its parameters, instantiate, then call."""
        errors = []
        for d in self.generic_fns[name]:
            call = e
            try:
                pre, call = self.bind_fn_args(d, e, ctx)
                own = [p for p in d.params if p.convention != "out" and p.name != "self"]
                if len(self.generic_fns[name]) > 1 and not any(p.kind == "variadic" for p in own):
                    # overloads by arity (`round(x)`, `round(x, ndigits)`): inference ignores extra arguments
                    names = {p.name for p in own if p.kind != "posonly"}
                    if len(call.args) > len(own) or any(k not in names for k, _ in call.kwargs):
                        raise err(e.span, f"`{name}` overload takes {len(own)} arguments")
                tenv = self.infer_bindings(d, call, ctx, pre)
                if d.where and not self.where_holds(d.where, tenv):
                    raise err(e.span, "its `where` clause does not hold")
            except TranslateError as ex:
                errors.append(ex.msg)
                continue
            sig = self.instantiate_fn(d, tenv, e.span)
            return self.user_call(sig, call.args, call.kwargs, ctx, e.span)
        raise err(e.span, f"cannot instantiate `{name}`: " + "; ".join(errors))

    def bind_fn_args(self, d: A.FuncDef, e: A.Call, ctx: Ctx) -> tuple[dict[str, Binding], A.Call]:
        """Function-typed arguments (made compile-time parameters in build.py): their bindings, and the call
        without them."""
        pre: dict[str, Binding] = {}
        fnargs = {mp.arg_index: mp for mp in d.metaparams if mp.arg_index is not None}
        if not fnargs:
            return pre, e
        if any(k >= len(e.args) for k in fnargs):
            raise err(e.span, "pass function arguments positionally")
        metas = {m.name: m for m in d.metaparams if m.arg_index is None}
        for k, mp in fnargs.items():
            fr = self.fnref_of(e.args[k], mp.kind, ctx, e.span)
            pre[mp.name] = fr
            # `f: def(T) thin -> U`: T and U are the function's own parameter and result types
            own = [p_ for p_ in fr.sig.params[len(fr.caps):] if p_.hidden is None]
            for pk, pp in zip(mp.kind.args, own):
                self.unify(pk, pp.type, metas, pre, e.span)
            if mp.kind.ret is not None and fr.sig.ret is not None:
                self.unify(mp.kind.ret, fr.sig.ret, metas, pre, e.span)
            rt_ = mp.kind.raises_type
            if rt_ is not None and not rt_.args and rt_.name in {m.name for m in d.metaparams}:
                # `def() raises E`: E is the function's error type, Never if it does not raise
                ev = fr.sig.err if fr.sig.err is not None else NEVER
                if pre.get(rt_.name, ev) != ev:
                    raise err(e.span, f"conflicting error types for `{rt_.name}`")
                pre[rt_.name] = ev
            elif fr.sig.err is not None and not mp.kind.raises:
                raise err(e.span, "passing a raising function to a parameter that does not raise")
        return pre, replace(e, args=[a for i, a in enumerate(e.args) if i not in fnargs])

    def unify(self, p: A.TypeRef, at: RType, metas: dict[str, A.MetaParam], tenv: dict[str, Binding],
              sp: Span) -> None:
        """Bind the compile-time parameters in the parameter type `p` from the argument's type `at`: a bare `T`,
        `Scalar[dt]`, `SIMD[dt, n]`, and the element types of List, Optional, Set and Dict. A mismatch binds
        nothing (the call is then checked against the instantiated signature as usual); two different bindings
        for one parameter are an error."""
        def bind(name: str, v: Binding) -> None:
            if name in tenv and tenv[name] != v:
                raise err(sp, f"conflicting bindings for `{name}`: {tenv[name]} and {v}")
            tenv[name] = v

        if p.name in metas and not p.args:
            mp = metas[p.name]
            if mp.kind.name == "DType":
                if at.is_int or at == BOOL or at.kind == "float":
                    bind(p.name, at)
            elif mp.kind.name not in ("Int", "Bool", "def", "SIMDLength"):
                bind(p.name, at)
            return
        args = [a for a in p.args if not a.name.startswith("mut=") and a.name not in ("_", "origin_of")]
        if p.name in self.generic_structs and at.kind == "struct" and at.name in self.structs and p.args:
            # `One[T]` against an instance of One: its parameters' bindings
            gd = self.generic_structs[p.name]
            inst_env = self.structs[at.name].tenv
            if at.name.startswith(p.name + "__") and all(mp.name in inst_env for mp in gd.metaparams):
                for mp, pa in zip(gd.metaparams, p.args):
                    b = inst_env[mp.name]
                    if isinstance(b, RType):
                        self.unify(pa, b, metas, tenv, sp)
                    elif pa.name in metas and not pa.args:
                        bind(pa.name, b)
            return
        if p.name == "Scalar" and len(args) == 1 and (at.is_int or at == BOOL or at.kind == "float"):
            self.unify(args[0], at, metas, tenv, sp)
        elif p.name == "SIMD" and len(args) == 2 and (at.kind in ("simd", "float") or at.is_int or at == BOOL):
            et, w = (at.args[0], int(at.name)) if at.kind == "simd" else (at, 1)
            self.unify(args[0], et, metas, tenv, sp)
            if args[1].name in metas and metas[args[1].name].kind.name in ("Int", "SIMDLength"):
                bind(args[1].name, w)
        elif (p.name, at.kind) in (("List", "list"), ("Optional", "optional"), ("Set", "set"), ("List", "array")) \
                and len(args) == 1:  # (a List literal argument types as an Array on its own)
            self.unify(args[0], at.args[0], metas, tenv, sp)
        elif p.name == "Dict" and at.kind == "dict" and len(args) == 2:
            self.unify(args[0], at.args[0], metas, tenv, sp)
            self.unify(args[1], at.args[1], metas, tenv, sp)
        elif at.kind == "struct" and at.name in self.structs and self.structs[at.name].decl.name == p.name:
            # an instance of a generic struct: its parameters as bound when it was instantiated
            info = self.structs[at.name]
            for mp, a in zip(info.decl.metaparams, args):
                if mp.name not in info.tenv:
                    continue
                v = info.tenv[mp.name]
                if a.name in metas and not a.args:
                    if isinstance(v, RType):
                        self.unify(a, v, metas, tenv, sp)
                    else:
                        bind(a.name, v)
                elif isinstance(v, RType):
                    self.unify(a, v, metas, tenv, sp)

    @staticmethod
    def sig_mentions(d: A.FuncDef, name: str) -> bool:
        """Whether a parameter `name` occurs in `d`'s argument or result types."""
        def mentions(t: Optional[A.TypeRef]) -> bool:
            return t is not None and (t.name == name or any(mentions(a) for a in t.args))
        return mentions(d.ret) or any(mentions(p.type) for p in d.params)

    def infer_bindings(self, d: A.FuncDef, e: A.Call, ctx: Ctx,
                       pre: Optional[dict[str, Binding]] = None) -> dict[str, Binding]:
        tenv: dict[str, Binding] = dict(pre or {})
        explicit = list(e.params)
        # explicit parameters bind, in order, the parameters after the `//` marker (Mojo: the ones before it are
        # infer-only)
        visible = [mp for mp in d.metaparams if not mp.name.startswith("m2v_some_") and not mp.infer_only
                   and mp.arg_index is None]
        kw_explicit = {x.name: x.value for x in explicit if isinstance(x, A.KwArg)}
        explicit = [x for x in explicit if not isinstance(x, A.KwArg)]
        if len(explicit) > len(visible) and not any(mp.variadic for mp in visible):
            raise err(e.span, f"`{d.name}` takes {len(visible)} explicit compile-time parameters")
        for i, mp in enumerate(visible):
            if mp.variadic:
                packed = any(p.kind == "pack" and p.type.args and p.type.args[0].name == mp.name for p in d.params)
                if not (packed and not explicit[i:]):  # (else bound from the pack's arguments, below)
                    tenv[mp.name] = tuple(self.bind_meta(replace(mp, variadic=False), a, ctx, e.span)
                                          for a in explicit[i:])
                break
            if i < len(explicit) and mp.kind.name == "Scalar" and len(mp.kind.args) == 1 \
                    and mp.kind.args[0].name not in tenv and any(m.name == mp.kind.args[0].name and m.infer_only
                                                                  for m in d.metaparams):
                # `dependent_type[Float64(2.2)]()`: the infer-only dtype is the value's type
                x = explicit[i]
                if isinstance(x, A.Call) and isinstance(x.func, A.Name) and x.func.id in ("Float64", "Float32"):
                    tenv[mp.kind.args[0].name] = RType("float", x.func.id)
                elif isinstance(x, A.Call) and isinstance(x.func, A.Name) and x.func.id in INT_TYPES:
                    tenv[mp.kind.args[0].name] = int_type(x.func.id)
            if i < len(explicit) and mp.kind.name == "SIMD" and len(mp.kind.args) == 2 \
                    and any(a.name not in tenv and any(m.name == a.name and m.infer_only for m in d.metaparams)
                            for a in mp.kind.args):
                # `my_sort[input2]()`: the infer-only dtype and width are the vector's
                xt = self.peek_type(explicit[i], ctx) if isinstance(explicit[i], A.Expr) else None
                if xt is not None and xt.kind == "simd":
                    for a, b in zip(mp.kind.args, (xt.args[0], int(xt.name))):
                        if a.name not in tenv and any(m.name == a.name and m.infer_only for m in d.metaparams):
                            tenv[a.name] = b
            if i < len(explicit):
                saved_tenv = self.tenv
                self.tenv = {**saved_tenv, **tenv}  # a parameter's type may be an earlier parameter (`v: T`)
                try:
                    tenv[mp.name] = self.bind_meta(mp, explicit[i], ctx, e.span)
                finally:
                    self.tenv = saved_tenv
        for k, a in kw_explicit.items():
            # (a keyword reaches infer-only parameters too: `f[T=Int](5)`)
            mp = next((m for m in d.metaparams if m.name == k and not m.name.startswith("m2v_some_")
                       and m.arg_index is None), None)
            if mp is None or k in tenv:
                raise err(e.span, f"`{d.name}` has no compile-time parameter `{k}` (or it is given twice)")
            tenv[k] = self.bind_meta(mp, a, ctx, e.span)
        for i, p in enumerate(d.params):
            if p.kind == "pack" and p.type.args and p.type.args[0].name not in tenv:
                tys = []
                for a in e.args[i:]:
                    at = self.peek_type(a, ctx)
                    if at is None and isinstance(a, A.FloatLit):
                        at = RType("float", "Float64")
                    if at is None:
                        raise err(a.span, "cannot infer the type of a variadic argument")
                    tys.append(STRING if at == SSTR else at)
                mp = next((m for m in d.metaparams if m.name == p.type.args[0].name), None)
                if mp is not None:
                    for at in tys:
                        self.check_bound(at, mp.kind, e.span)
                tenv[p.type.args[0].name] = tuple(tys)
        for mp in d.metaparams:
            if mp.kind.name == "Origin" and mp.name not in tenv:
                # `origin: Origin[mut=is_mutable]`: the caller's origin; its `mut` is the `ref` argument's mutability
                tenv[mp.name] = StrConst("m2v_origin")
                mv = next((a.name[4:] for a in mp.kind.args if a.name.startswith("mut=")), None)
                if mv is not None and mv not in tenv and any(m.name == mv for m in d.metaparams):
                    i = next((k for k, p in enumerate(d.params) if p.convention == "ref"), None)
                    arg = e.args[i] if i is not None and i < len(e.args) else None
                    v = ctx.lookup(arg.id) if isinstance(arg, A.Name) else None
                    if v is None or v.conv not in ("read", "loopvar", "mut", "local", "var"):
                        raise err(e.span, f"the origin `{mp.name}` of an argument that is not a variable")
                    tenv[mv] = v.conv == "mut" or (v.conv in ("local", "var") and v.mutable)
        for mp in d.metaparams:
            if mp.name.startswith("m2v_om_") and mp.name not in tenv:
                pn = mp.name[len("m2v_om_"):]
                i = next(k for k, p in enumerate(d.params) if p.name == pn)
                arg = e.args[i] if i < len(e.args) else dict(e.kwargs).get(pn)
                v = ctx.lookup(arg.id) if isinstance(arg, A.Name) else None
                if v is None or v.conv not in ("read", "loopvar", "mut", "local", "var"):
                    raise err(e.span, f"`origin_of({pn}).mut` for an argument that is not a variable")
                # (a `read` argument or loop variable is immutable; a `mut` argument or a `var` local is mutable)
                tenv[mp.name] = v.conv == "mut" or (v.conv in ("local", "var") and v.mutable)
        # infer the rest from argument types: first by matching each parameter's declared type against its
        # argument's type, then the special cases below
        metas = {mp.name: mp for mp in d.metaparams if mp.name not in tenv}
        if metas:
            for i, p in enumerate(d.params):
                arg = e.args[i] if i < len(e.args) else dict(e.kwargs).get(p.name)
                if arg is None or p.type is None or isinstance(arg, A.Lambda):
                    continue
                saved_pre, saved_tmp, saved_pend = list(ctx.pre), ctx.tmp, dict(ctx.pending)
                try:
                    _, at = self.expr(arg, ctx)
                except TranslateError:
                    continue
                finally:
                    ctx.pre, ctx.tmp, ctx.pending = saved_pre, saved_tmp, saved_pend
                if ctx.in_spec and at == SPECINT:
                    st = self.static_type(arg, ctx)  # spec values join `int` arithmetic; infer the declared type
                    if st is not None and (st.is_int or st == SPECNAT):
                        at = st
                self.unify(p.type, at, metas, tenv, e.span)
            for name in list(tenv):
                if name in metas and not isinstance(tenv[name], (int, bool)) and metas[name].kind.name != "DType":
                    self.check_bound(tenv[name], metas[name].kind, e.span)  # type: ignore[arg-type]
        by_name = {p.name: i for i, p in enumerate(d.params)}
        for mp in d.metaparams:
            if mp.name in tenv:
                continue
            arg = None
            for i, p in enumerate(d.params):
                if p.type is not None and p.type.name == mp.name and not p.type.args:
                    if i < len(e.args):
                        arg = e.args[i]
                    else:
                        arg = dict(e.kwargs).get(p.name)
                    break
            if arg is None:
                # `x: Span[T, _]` / `x: List[T]` with a List/Array/Span variable argument: T is its element type
                for i, p in enumerate(d.params):
                    if p.type is None or p.type.name not in ("Span", "List") or i >= len(e.args):
                        continue
                    targs = [ta for ta in p.type.args if not ta.name.startswith("mut=") and ta.name not in ("_", "origin_of")]
                    if len(targs) == 1 and targs[0].name == mp.name and not targs[0].args \
                            and isinstance(e.args[i], A.Name):
                        av = ctx.lookup(e.args[i].id)
                        et = av.span.et if av is not None and av.span is not None else (
                            av.type.args[0] if av is not None and av.type.kind in ("list", "array") else None)
                        if et is not None:
                            tenv[mp.name] = et
                            break
                if mp.name in tenv:
                    continue
                if mp.default is not None:
                    try:
                        tenv[mp.name] = self.bind_meta(mp, mp.default, ctx, e.span)
                    except TranslateError:
                        # an opaque function's defaulted parameter that its signature never mentions (`hash`'s
                        # `HasherType`): the body is not translated, so the parameter has no effect here
                        if "m2v_opaque" not in d.other_decorators or self.sig_mentions(d, mp.name):
                            raise
                        tenv[mp.name] = UNIT
                    continue
                raise err(e.span, f"cannot infer `{mp.name}`; pass it explicitly as `{d.name}[...]`")
            if mp.kind.name == "def":
                tenv[mp.name] = self.fnref_of(arg, mp.kind, ctx, e.span)
                continue
            saved_pre, saved_tmp, saved_pend = list(ctx.pre), ctx.tmp, dict(ctx.pending)
            try:
                _, at = self.expr(arg, ctx)
            finally:
                ctx.pre, ctx.tmp, ctx.pending = saved_pre, saved_tmp, saved_pend
            if mp.kind.name in ("Int", "Bool"):
                raise err(e.span, f"cannot infer value parameter `{mp.name}`")
            if ctx.in_spec and at == SPECINT:
                st = self.static_type(arg, ctx)  # spec values join `int` arithmetic; infer the declared type
                if st is not None and (st.is_int or st == SPECNAT):
                    at = st
            self.check_bound(at, mp.kind, e.span)
            tenv[mp.name] = at
        return tenv

    def _copyable_field(self, t: RType) -> bool:
        if t.trivial or t.kind in ("string", "arc"):
            return True  # (copying an ArcPointer copies the pointer: the value stays shared)
        if t.kind in ("list", "array"):
            return self.is_copy_type(t.args[0])
        if t.kind == "struct":
            info = self.structs[t.name]
            return info.copyable and all(self._copyable_field(ft) for _, ft in info.fields)
        if t.kind == "variant":
            return all(self._copyable_field(m) for m in t.args)
        return False

    @staticmethod
    def _name_overloads(base: str, group: list[FnSig]) -> None:
        if len(group) == 1:
            group[0].rust = base
            return
        for k, sig in enumerate(group):
            sig.rust = f"{base}__{k}"

    DTYPE_PREDICATES = {
        "is_floating_point": lambda t: t.kind == "float",
        "is_integral": lambda t: t.is_int,
        "is_signed": lambda t: t.kind == "float" or (t.is_int and t.int_info.signed),
        "is_unsigned": lambda t: t.is_int and not t.int_info.signed,
        "is_numeric": lambda t: t.kind == "float" or t.is_int,
        "is_bool": lambda t: t == BOOL,
    }

    def dtype_value(self, e: A.Expr, ctx: Optional[Ctx] = None) -> Optional[RType]:
        """The element type a DType expression denotes (`DType.int32`, a DType parameter, or `v.dtype` of a
        SIMD / scalar value), or None."""
        if isinstance(e, A.Attribute) and isinstance(e.value, A.Name) and e.value.id == "Self" \
                and isinstance(self.tenv.get(e.attr), RType):
            e = A.Name(e.span, e.attr)  # `Self.dtype` of a struct's DType parameter
        if isinstance(e, A.Attribute) and e.attr == "dtype" and ctx is not None:
            t = self.static_simd_type(e.value, ctx)
            if t is not None:
                return t.args[0] if t.kind == "simd" else t
        if isinstance(e, A.Attribute) and isinstance(e.value, A.Name) and e.value.id == "DType":
            try:
                return self.dtype(A.TypeRef(f"DType.{e.attr}", [], e.span))
            except TranslateError:
                return None
        if isinstance(e, A.Name) and isinstance(self.tenv.get(e.id), RType):
            t = self.tenv[e.id]
            return t if t.is_int or t == BOOL or t.kind == "float" else None  # type: ignore[union-attr]
        return None

    def static_simd_type(self, e: A.Expr, ctx: Ctx) -> Optional[RType]:
        """The SIMD / scalar numeric type of a value or a type expression (`x`, `SIMD[DType.f32, 2]`), or None."""
        if isinstance(e, A.Subscript) and isinstance(e.value, A.Name) and e.value.id in ("SIMD", "Scalar") \
                and ctx.lookup(e.value.id) is None:
            try:
                t = self.resolve_type(self.type_from_expr(e))
            except TranslateError:
                return None
        else:
            if isinstance(e, A.Name) and ctx.lookup(e.id) is None:
                return None
            t = self.peek_type(e, ctx)
        if t is not None and (t.kind in ("simd", "float") or t.is_int or t == BOOL):
            return t
        return None

    # std/math/constants.mojo (FloatLiterals: exact until they become a Float64)
    MATH_CONSTANTS = {"pi": "3.1415926535897932384626433832795028841971693993751058209749445923",
                      "e": "2.7182818284590452353602874713526624977572470936999595749669676277",
                      "tau": "6.2831853071795864769252867665590057683943387987502116419498891846",
                      "log2e": "1.442695040888963407359924681001892137426646"}

    # FloatLiteral's special members, as Rust float expressions (the type is appended)
    FLOAT_SPECIALS = {"infinity": "1.0 / 0.0_", "negative_infinity": "-1.0 / 0.0_", "nan": "0.0 / 0.0_",
                      "negative_zero": "-0.0_"}

    # std.sys target queries: the same on every supported host (64-bit, little-endian, code that runs on the CPU),
    # except `has_accelerator()`, which `host_query` answers
    TARGET_QUERIES = {"has_accelerator": None, "is_gpu": False, "is_64bit": True, "is_32bit": False,
                      "is_little_endian": True, "is_big_endian": False}

    def host_query(self, name: str, span: Span) -> bool:
        try:
            return host_query(name)
        except HostUnknown as ex:
            raise err(span, f"{name}(): {ex}")

    def const_eval(self, e: A.Expr):  # -> int | bool
        """Exact (arbitrary-precision) evaluation of comptime expressions: ints and Bools."""
        if isinstance(e, A.KwArg):
            e = e.value  # `f[width=4]()` read positionally by a builtin (`unsafe_load`, `vectorize`, ...)
        if isinstance(e, A.Subscript) and isinstance(e.value, A.Name) and e.value.id in self.param_aliases \
                and e.kw is None:
            return self.const_eval(self.expand_param_alias(e.value.id, list(e.index), e.span))
        if self.uses_reflect and isinstance(e, A.Call):
            rw = self.reflect_rewrite(e)
            if isinstance(rw, A.IntLit):
                return rw.value  # `reflect[T].field_count()`, `.field_offset[index=k]()`
        if isinstance(e, A.Subscript) and isinstance(e.value, A.Name) and e.value.id in self.trivial_preds \
                and e.kw is None and len(e.index) == 1 and (self.cur is None or self.cur.lookup(e.value.id) is None):
            # `IsTriviallyCopyable[T]`: a compile-time Bool
            return self.trivially(self.TRIVIAL_PREDICATES[self.trivial_preds[e.value.id]], self.type_from_expr(e.index[0]))
        if isinstance(e, A.IntLit):
            return e.value
        if isinstance(e, A.BoolLit):
            return e.value
        if isinstance(e, A.Call) and isinstance(e.func, A.Name) and e.func.id == "m2v_comptime_where" and len(e.args) == 2:
            if not self.const_eval(e.args[0]):
                raise err(e.span, "a comptime declaration's `where` condition does not hold (Mojo rejects it)")
            return self.const_eval(e.args[1])
        if isinstance(e, A.Call) and isinstance(e.func, A.Name) and e.func.id == "ord" and len(e.args) == 1 \
                and isinstance(e.args[0], A.StrLit) and len(e.args[0].value) == 1 and not e.kwargs:
            return ord(e.args[0].value)
        if isinstance(e, A.Call) and isinstance(e.func, A.Name) and e.func.id in self.TARGET_QUERIES \
                and e.func.id in self.sys_layout_names and not e.args and not e.kwargs and e.func.id not in self.fns:
            value = self.TARGET_QUERIES[e.func.id]
            return self.host_query(e.func.id, e.span) if value is None else value
        if isinstance(e, A.Call) and isinstance(e.func, A.Attribute) and e.func.attr in TARGET_METHODS \
                and isinstance(e.func.value, A.Name) and e.func.value.id == "CompilationTarget" \
                and not e.args and not e.kwargs and "CompilationTarget" not in self.structs:
            return self.host_query(e.func.attr, e.span)
        if isinstance(e, A.Call) and isinstance(e.func, A.Name) and e.func.id == "bit_width_of" \
                and e.func.id in self.sys_layout_names and e.func.id not in self.fns and len(e.params) == 1 \
                and not e.args and not e.kwargs:
            bt = self.resolve_type(self.type_from_expr(e.params[0]))
            if bt.is_int:
                return bt.int_info.bits
            if bt.kind == "float":
                return 64 if bt.name == "Float64" else 32
            if bt == BOOL:
                return 1  # DType.bool's bit width
            raise err(e.span, f"bit_width_of[{bt}]()")
        if isinstance(e, A.Call) and isinstance(e.func, A.Name) and e.func.id in ("size_of", "align_of") \
                and e.func.id in self.sys_layout_names and e.func.id not in self.fns and len(e.params) == 1 \
                and not e.args and not e.kwargs:
            size, align = self.layout(self.resolve_type(self.type_from_expr(e.params[0])), e.span)
            return size if e.func.id == "size_of" else align
        if isinstance(e, A.Call) and isinstance(e.func, A.Name) and e.func.id == "comptime" and len(e.args) == 1 \
                and not e.kwargs and (self.cur is None or self.cur.lookup("comptime") is None):
            return self.const_eval(e.args[0])  # `comptime (expr)`
        if isinstance(e, A.Subscript) and isinstance(e.value, A.Name) and len(e.index) == 1 and e.kw is None \
                and self.cur is not None and self.cur.lookup(e.value.id) is None:
            cv = self.cur.cval(e.value.id)
            if isinstance(cv, LocalExprConst) and isinstance(self.expr_consts[cv.key][1], A.ListLit):
                elts = self.expr_consts[cv.key][1].elts
                k = self.const_eval(e.index[0])
                if isinstance(k, bool) or not 0 <= k < len(elts):
                    raise err(e.span, f"comptime index {k} out of range")
                return self.const_eval(elts[k])  # `my_constants[idx]` of a comptime List literal
        if isinstance(e, A.Call) and isinstance(e.func, A.Name) and e.func.id == "len" and len(e.args) == 1 \
                and isinstance(e.args[0], A.Name) and self.cur is not None and self.cur.lookup(e.args[0].id) is None:
            cv = self.cur.cval(e.args[0].id)
            if isinstance(cv, LocalExprConst) and isinstance(self.expr_consts[cv.key][1], A.ListLit):
                return len(self.expr_consts[cv.key][1].elts)  # `len(primes)` of a comptime List literal
        if isinstance(e, A.Call) and isinstance(e.func, A.Name) and e.func.id == "conforms_to":
            return self._where(e)  # `comptime if conforms_to(T, Trait):` inside a generic body
        if isinstance(e, A.Call) and isinstance(e.func, A.Attribute) and not e.args and not e.kwargs \
                and e.func.attr in self.DTYPE_PREDICATES:
            dt = self.dtype_value(e.func.value)
            if dt is not None:
                return self.DTYPE_PREDICATES[e.func.attr](dt)  # `dtype.is_floating_point()` and friends
        if isinstance(e, A.Name):
            if self.cur is not None:
                if self.cur.lookup(e.id) is None:
                    v = self.cur.cval(e.id)
                    if isinstance(v, LocalExprConst):
                        raise err(e.span, f"`{e.id}` is not a comptime integer or Bool")
                    if v is not None:
                        return v
            b = self.tenv.get(e.id)
            if isinstance(b, TypedInt):
                raise err(e.span, f"the {b.type} parameter `{e.id}` in a compile-time expression (its fixed-width "
                                  "arithmetic is not modeled there)")
            if isinstance(b, (int, bool)) and not isinstance(b, RType):
                return b
            if e.id in self.consts:
                return self.consts[e.id][1]
        if isinstance(e, A.Attribute) and isinstance(e.value, A.Name):
            b = self.member_of(e.value.id, e.attr)
            if isinstance(b, (int, bool)) and not isinstance(b, RType):
                return b
        if isinstance(e, A.Call) and not e.kwargs and self.cur is not None and (
                (isinstance(e.func, A.Attribute) and e.func.attr == "__len__" and not e.args
                 and isinstance(e.func.value, A.Name)) or
                (isinstance(e.func, A.Name) and e.func.id == "len" and len(e.args) == 1 and isinstance(e.args[0], A.Name))):
            pn = e.func.value.id if isinstance(e.func, A.Attribute) else e.args[0].id
            pv = self.cur.lookup(pn)
            if pv is not None and pv.type.kind == "tuple":
                return len(pv.type.args)  # a pack's length (`args.__len__()`)
        if isinstance(e, A.Call) and isinstance(e.func, A.Attribute) and e.func.attr == "is_power_of_two" \
                and not e.args and not e.kwargs:
            v = self.const_eval(e.func.value)
            if isinstance(v, int) and not isinstance(v, bool):
                return v > 0 and v & (v - 1) == 0  # `Int.is_power_of_two`: false for 0 and negative values
        lv = self.cur.lookup(e.func.id) if self.cur is not None and isinstance(e, A.Call) \
            and isinstance(e.func, A.Name) else None
        local_fn = lv is not None and lv.conv == "fnref" and lv.fnref is not None and not lv.fnref.caps
        if isinstance(e, A.Call) and isinstance(e.func, A.Name) and not e.kwargs and not e.params \
                and (local_fn or (len(self.fns.get(e.func.id, [])) == 1 and lv is None)):
            # a call of a user function (or a nested one without captures) whose body is `return <comptime
            # expression>` (`Array[Int, size()]`): evaluated with its arguments substituted, as Mojo runs it at
            # compile time
            d = lv.fnref.sig.decl if local_fn else self.fns[e.func.id][0].decl
            body = [x for x in d.body if not (isinstance(x, A.ExprStmt) and isinstance(x.value, A.StrLit))]
            depth = getattr(self, "_ct_call_depth", 0)
            if len(body) == 1 and isinstance(body[0], A.Return) and body[0].value is not None and not d.metaparams \
                    and len(d.params) == len(e.args) and depth < 20 \
                    and all(p.kind in ("normal", "posonly") and p.type is not None and p.type.name in ("Int", "Bool")
                            and not p.type.args for p in d.params) \
                    and d.ret is not None and d.ret.name in ("Int", "Bool") and not d.ret.args:
                vals = [self.const_eval(a) for a in e.args]
                mapping = {p.name: (A.BoolLit(a.span, v) if isinstance(v, bool) else A.IntLit(a.span, v))
                           for p, v, a in zip(d.params, vals, e.args)}
                body_e = A.subst_names(body[0].value, mapping)
                if body_e is not None:
                    self._ct_call_depth = depth + 1
                    try:
                        return self.const_eval(body_e)
                    finally:
                        self._ct_call_depth = depth
        if isinstance(e, A.UnaryOp) and e.op == "not":
            return not self.const_eval(e.operand)
        if isinstance(e, A.BoolOp):
            vals = [self.const_eval(v) for v in e.values]
            return all(vals) if e.op == "and" else any(vals)
        if isinstance(e, A.Compare) and len(e.ops) == 1 and e.ops[0] in ("==", "!=") \
                and self.dtype_value(e.left, self.cur) is not None and self.dtype_value(e.comparators[0], self.cur) is not None:
            same = self.dtype_value(e.left, self.cur) == self.dtype_value(e.comparators[0], self.cur)
            return same if e.ops[0] == "==" else not same  # DType equality is a compile-time fact
        if isinstance(e, A.Compare):
            left = self.const_eval(e.left)
            for op, c in zip(e.ops, e.comparators):
                right = self.const_eval(c)
                ok = {"<": left < right, "<=": left <= right, ">": left > right, ">=": left >= right,
                      "==": left == right, "!=": left != right}.get(op)
                if ok is None:
                    raise err(e.span, f"comptime `{op}`")
                if not ok:
                    return False
                left = right
            return True
        if isinstance(e, A.IfExp):
            return self.const_eval(e.body) if self.const_eval(e.test) else self.const_eval(e.orelse)
        if isinstance(e, A.UnaryOp) and e.op in "-+":
            v = self.const_eval(e.operand)
            return -v if e.op == "-" else v
        if isinstance(e, A.BinOp):
            a, b = self.const_eval(e.left), self.const_eval(e.right)
            if e.op == "+":
                return a + b
            if e.op == "-":
                return a - b
            if e.op == "*":
                return a * b
            if e.op == "//" and b != 0:
                return a // b
            if e.op == "%" and b != 0:
                return a % b
            if e.op == "/" and b != 0 and not isinstance(a, bool) and not isinstance(b, bool) and a % b == 0:
                # an exact division (IntLiterals divide exactly, Int parameters by flooring: the same here)
                return a // b
            if e.op == "**" and b >= 0:
                return a ** b
            if e.op == "<<" and b >= 0:
                return a << b
            if e.op == ">>" and b >= 0:
                return a >> b
            if e.op in ("&", "|", "^") and not isinstance(a, bool) and not isinstance(b, bool):
                return {"&": a & b, "|": a | b, "^": a ^ b}[e.op]  # two's complement, as Python's ints
        raise err(e.span, "not a supported comptime integer expression")

    @staticmethod
    def _comptime_default(e: A.Expr) -> bool:
        if isinstance(e, (A.IntLit, A.BoolLit, A.NoneLit)):
            return True
        if isinstance(e, A.Call) and isinstance(e.func, A.Name) and e.func.id == "m2v_opaque_default":
            return True
        if isinstance(e, A.UnaryOp) and e.op == "-" and isinstance(e.operand, A.IntLit):
            return True
        return isinstance(e, A.Name)

    def signature(self, d: A.FuncDef, struct: Optional[str] = None) -> FnSig:
        spec_fn = d.specs.mode in ("spec", "proof")
        span_view: Optional[str] = None  # `return Span(xs)`: the parameter whose span a call denotes
        if d.specs.mode == "spec" and (d.specs.ensures or d.specs.ensures_err):
            raise err(d.span, "@spec functions cannot have @ensures (state the fact as a @proof lemma)")
        params: list[ParamInfo] = []
        out_param = None
        out_type = None
        is_init = struct is not None and d.name == "__init__"
        if is_init:
            if d.self_convention != "out":
                raise err(d.span, "`__init__` must take `out self`")
            if any(p.kind == "kwonly" and p.name in ("copy", "move") for p in d.params):
                raise err(d.span, "custom copy/move initializers are not supported (the synthesized ones are)")
        elif struct is not None and not d.is_static:
            conv = d.self_convention or "read"
            if conv == "ref":
                conv = "read"  # `ref self`: read-only here, as `ref` arguments (a mutation through it is rejected)
            if conv == "deinit":
                sd = self.structs[struct].decl if struct in self.structs else None
                if sd is None or any(m.name == "__del__" for m in sd.methods) or d.name == "__del__":
                    raise err(d.span, "`deinit self` methods of a struct with a destructor are not supported")
                conv = "var"  # consumes self; without a destructor to skip, the same as an owned `var self`
            if conv == "out":
                raise err(d.span, "`out self` outside `__init__`")
            params.append(ParamInfo("self", conv, RType("struct", struct)))
        fn_params: dict[str, FnRef] = {}
        bitcasts: list[bool] = []
        A.transform(d.body, lambda x: bitcasts.append(True) if isinstance(x, A.Attribute)
                    and x.attr == "unsafe_bitcast" else None)
        for p in d.params:
            if bitcasts and p.type is not None and p.type.name in ("Pointer", "UnsafePointer") \
                    and not any(a.name.endswith("UntrackedOrigin") for a in p.type.args):
                p = replace(p, type=self.untrack_ptr_type(p.type))  # it is reinterpreted: untracked memory
            if p.convention == "deinit":
                raise err(p.span, "`deinit` arguments")
            if p.type is not None and isinstance(self.tenv.get(p.type.name), FnRef):
                fn_params[p.name] = self.tenv[p.type.name]  # type: ignore[assignment]
                continue
            by_ref = p.convention == "ref"
            if by_ref:
                # Mojo rejects mutation through a plain `ref` argument, so it is read-only (docs/semantics-facts.md).
                p = replace(p, convention="read")
            if p.kind == "pack":
                # `*args: *Ts`: the arguments as a tuple of their types (Ts is bound to them at each call)
                b = self.tenv.get(p.type.args[0].name) if p.type.args else None
                if not isinstance(b, tuple) or not all(isinstance(x, RType) for x in b) or spec_fn:
                    raise err(p.span, "a heterogeneous variadic parameter outside an instantiation")
                params.append(ParamInfo(p.name, p.convention, RType("tuple", "", tuple(b)), p.default, p.kind,
                                        by_ref=False))
                continue
            t = self.resolve_type(p.type, spec_fn)
            if p.convention == "out":
                if out_param is not None or d.ret is not None:
                    raise err(p.span, "only one `out` argument and no `->` result")
                out_param, out_type = p.name, t
                continue
            if p.default is not None and not self._comptime_default(p.default) \
                    and not (t.kind == "thinfn" and isinstance(p.default, A.Lambda) and p.default.captures in (None, [])) \
                    and not (isinstance(p.default, A.StrLit) and ("m2v_opaque" in d.other_decorators
                                                                  or t.kind == "string")):
                raise err(p.default.span, "default values must be literals or comptime constants")
            if t.kind == "span":
                # the base slice (`&[T]` / `&mut [T]`) plus hidden offset and length arguments
                if p.convention not in ("read",) or by_ref:
                    raise err(p.span, "a Span argument is passed by value (its mutability is `Span[mut=True, ...]`)")
                params.append(ParamInfo(p.name, "mut" if t.name == "mut" else "read", t, None, p.kind))
                params.append(ParamInfo(f"m2v_off_{p.name}", "read", INT, kind="span_off",
                                        hidden=A.Name(p.span, "?span")))
                params.append(ParamInfo(f"m2v_len_{p.name}", "read", INT, kind="span_len",
                                        hidden=A.Name(p.span, "?span")))
                continue
            if t.kind == "ptr":
                # the pointee memory travels as a hidden region argument (&mut for mut pointers): the permission
                if spec_fn:
                    raise err(p.span, "pointers in @spec/@proof functions")
                key = f"m2v_rg_{p.name}"
                mut, _ = self.ptr_parts(t)
                t = self.ptr_of(t.args[0], mut, key)
                params.append(ParamInfo(p.name, "read", t, p.default, p.kind))
                params.append(ParamInfo(key, "mut" if mut else "read", RType("region", "", (t.args[0],)),
                                        kind="region", hidden=A.Name(p.span, "?region")))
                continue
            if p.kind == "kwvariadic":
                # `**kwargs: T`: a StringDict of the remaining keyword arguments, in the order given
                if t.kind in ("span", "ptr", "region") or spec_fn:
                    raise err(p.span, f"a keyword-variadic parameter of {t}")
                t = RType("dict", "", (STRING, t))
            if p.kind == "variadic":
                # `*values: T` is a read-only list of the remaining positional arguments (a VariadicList reads
                # the same values: `len`, indexing, iteration)
                if t.kind in ("span", "ptr", "region") or spec_fn:
                    raise err(p.span, f"a variadic parameter of {t}")
                t = list_of(t)
            params.append(ParamInfo(p.name, p.convention, t, p.default, p.kind, by_ref=by_ref))
        if is_init:
            ret = RType("struct", struct)
        else:
            ret = out_type if out_param else self.resolve_type(d.ret, spec_fn)
            if ret.kind == "ptr":
                raise err(d.span, "returning a pointer (its allocation cannot be tracked)")
            if ret.kind == "span":
                # only a view of an argument, `return Span(xs)`: a call then denotes that argument's span (the
                # function itself is not emitted)
                body = [st for st in d.body if not isinstance(st, A.SpecStmt)]
                rv = body[0].value if len(body) == 1 and isinstance(body[0], A.Return) else None
                if isinstance(rv, A.Call) and isinstance(rv.func, A.Name) and rv.func.id == "Span" and len(rv.args) == 1:
                    rv = rv.args[0]
                if not (isinstance(rv, A.Name) and rv.id in [p.name for p in d.params]):
                    raise err(d.span, "returning a Span (its base cannot be tracked; return a List)")
                span_view = rv.id
        errt = None
        if d.raises:
            if spec_fn:
                raise err(d.span, "@spec/@proof functions cannot raise")
            errt = self.resolve_type(d.raises_type) if d.raises_type else ERROR
            if errt == NEVER:
                errt = None  # `raises E` with E bound to Never: does not raise
            elif errt.kind not in ("error", "struct", "variant"):
                raise err(d.span, f"raising {errt} (only Error, a struct or a Variant)")
        if spec_fn and any(p.conv != "read" for p in params):
            raise err(d.span, "@spec/@proof functions take only immutable arguments")
        # closure conversion: functions bound to parameters bring their captures as hidden arguments
        fnrefs = dict(fn_params)
        for mp in d.metaparams:
            b = self.tenv.get(mp.name)
            if isinstance(b, FnRef) and mp.kind.name == "def":
                fnrefs[mp.name] = b
        inner: dict[str, FnRef] = {}
        seen: dict[int, FnRef] = {}
        for fname, fr in fnrefs.items():
            if id(fr) in seen:
                inner[fname] = seen[id(fr)]
                continue
            new_caps = []
            for j, (conv, ct, cexpr) in enumerate(fr.caps):
                hp = f"m2v_c{j}_{fname}"
                params.append(ParamInfo(hp, conv, ct, hidden=cexpr))
                new_caps.append((conv, ct, A.Name(d.span, hp)))
            inner[fname] = FnRef(fr.sig, new_caps, fr.key)
            seen[id(fr)] = inner[fname]
        sig = FnSig(d.name, params, ret, out_param, errt, d.specs.mode, d, struct, is_init)
        sig.span_view = span_view
        sig.fn_params = inner
        if d.is_async:
            if spec_fn:
                raise err(d.span, "@spec/@proof functions cannot be async")
            if d.raises:
                # Mojo 1.2 cannot compile raising coroutines (docs/semantics-facts.md)
                raise err(d.span, "raising async functions (Mojo 1.2 fails to compile them)")
            sig.is_async = True
        return sig
