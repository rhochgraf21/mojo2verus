"""Emitter mixin: Statements: ASAP destruction, call hoisting, spec twins, closures, and patterns."""

from __future__ import annotations

import json
import os
import re
from dataclasses import replace
from typing import Optional, Union

from .. import apilog, ast as A
from ..parse import Span
from ..types import (BOOL, ERROR, INT, INT_TYPES, SPECINT, SSTR, STRING, UNIT, WRITER, RType, int_type, list_of,
                     seq_of)
from .common import (BIN_ARITH, Ctx, DLive, FloatConst, FnRef, FnSig, LocalExprConst, PRELUDE_DIV, ParamInfo,
                     ReflectHandle, ReflectTypes, SpanViewUse, StrConst, StructInfo, TranslateError, Var,
                     _pure_reads, _root_name, binding_key, err, rname, rust_str, user_defined)


class StatementsMixin:
    # ------------------------------------------------------------- statements

    # ------------------------------------------------------------- ASAP destruction
    # Mojo destroys a value right after its last use (docs/semantics-facts.md): after the statement that
    # uses it last; an argument or receiver of a call right after that call (calls inside a statement are hoisted
    # into temporaries in evaluation order, so the statement-level rule applies to them); several values dying at
    # one point in reverse declaration order; a branch that does not use a value destroys it at its start; a value
    # used in a loop after the loop; an unused value right after its declaration (or at the start of the body,
    # for an owned argument). Moves (`x^`) end a value's life without its destructor. The cases these rules do
    # not cover are rejected.

    _dtor_cache: Optional[tuple[int, bool]] = None

    def dtor_active(self, ctx: Ctx) -> bool:
        if ctx.mode != "exec" or ctx.in_spec:
            return False
        if self._dtor_cache is None:
            # any struct declaration with a destructor (generic ones count before they are instantiated)
            self._dtor_cache = (0, any(isinstance(d, A.StructDef) and "m2v_opaque" not in d.decorators
                                       and any(m.name in ("__deinit__", "__del__")
                                                                           for m in d.methods)
                                       for d in self.m.decls))
        return self._dtor_cache[1]

    def dtor_nested(self, t: RType) -> bool:
        """A destructor inside a type that is not a struct (a List, Optional, tuple or pointer of such values)."""
        if t.kind == "struct":
            return False
        return any(self.has_dtor(a) or self.dtor_nested(a) for a in t.args)

    def _dl_mentions(self, ent: "DLive", x: object) -> bool:
        if isinstance(x, A.Attribute) and ent.field and isinstance(x.value, A.Name) and x.value.id == "self":
            return x.attr == ent.name
        if isinstance(x, A.Name):
            return x.id == ("self" if ent.field else ent.name)
        if isinstance(x, (list, tuple)):
            return any(self._dl_mentions(ent, y) for y in x)
        if isinstance(x, (A.Lambda, A.FuncDef)) and x.captures and any(
                c[1] == ("self" if ent.field else ent.name) for c in x.captures):
            return True
        if isinstance(x, A.NestedDef):
            return self._dl_mentions(ent, x.func.body) or self._dl_mentions(ent, x.func.captures or [])
        if hasattr(x, "__dataclass_fields__") and not isinstance(x, (Span, A.TypeRef)):
            if id(x) in self._dl_skip:
                return not ent.field and ent.name == self._dl_skip[id(x)]  # a hoisted call: its temporary
            return any(self._dl_mentions(ent, getattr(x, f)) for f in x.__dataclass_fields__)
        return False

    _dl_skip: dict = {}  # id of an original call node hoisted into a temporary -> the temporary's name
    _dl_accounted: set = set()  # (line, col) of the calls producing values with destructors that are owned
    _peeking = 0

    def _dl_used(self, ent: "DLive", seq: list) -> bool:
        """`ent` is read in `seq` (statements, run in order) before a plain assignment replaces it."""
        for st in seq:
            if not ent.field and isinstance(st, A.Assign) and isinstance(st.target, A.Name) \
                    and st.target.id == ent.name:
                return self._dl_mentions(ent, st.value)
            if self._dl_mentions(ent, st):
                return True
        return False

    def _dl_live_after(self, ent: "DLive", ctx: Ctx, rest: list) -> bool:
        seq = list(rest)
        for d, nodes in reversed(ctx.dcont):
            if d >= ent.depth:
                seq += nodes
        return self._dl_used(ent, seq)

    def _dl_drop(self, ents: list["DLive"], ctx: Ctx, sp: Span, start: bool = False) -> None:
        if not ents:
            return
        fields = [e for e in ents if e.field]
        locs = [e for e in ents if not e.field]
        if fields and (locs or (len(fields) > 1 and not start)):
            raise err(sp, "several fields of `self` (or fields and locals) destroyed at one point: Mojo's order "
                          "there is not modeled")
        for e in fields + list(reversed(locs)):
            self.line(f"{e.rust}.m2v_drop({self.drop_args(e.type, ctx)});", sp)
            ctx.dlive.remove(e)

    def _dl_drop_lines(self, ctx: Ctx, keep: int, sp: Span) -> list[str]:
        """The destructor calls for the values declared at scope depth > `keep`, when control leaves them."""
        ents = [e for e in ctx.dlive if e.depth > keep]
        if any(e.field for e in ents):
            raise err(sp, "leaving a `deinit` method early while fields of `self` with destructors are live")
        return [f"{e.rust}.m2v_drop({self.drop_args(e.type, ctx)});" for e in reversed(ents)]

    def _dl_register(self, name: str, ctx: Ctx, sp: Span) -> None:
        v = ctx.lookup(name)
        if v is None:
            return
        if self.dtor_nested(v.type):
            raise err(sp, f"`{name}`: a {v.type} holding values with destructors is not modeled")
        if self.has_dtor(v.type):
            if any(e.name == name and not e.field for e in ctx.dlive):
                raise err(sp, f"`{name}` shadows a live value with a destructor")
            if v.conv not in ("local", "var"):
                raise err(sp, f"`{name}`: a {v.conv} binding of a value with a destructor")
            ctx.dlive.append(DLive(name, v.rust, v.type, len(ctx.scopes)))

    def dl_params(self, sig: FnSig, ctx: Ctx) -> None:
        """Owned arguments (and the fields of `self` in a `deinit` method) start live."""
        if not self.dtor_active(ctx):
            return
        d = sig.decl
        for p in sig.params:
            if self.dtor_nested(p.type):
                raise err(d.span, f"an argument of type {p.type} (holding values with destructors) is not modeled")
            if p.name == "self" and sig.owner is not None:
                info = self.structs[sig.owner]
                if d.self_convention == "deinit":
                    for fname, ft in info.fields:
                        if self.has_dtor(ft):
                            ctx.dlive.append(DLive(fname, f"self.{rname(fname)}", ft, len(ctx.scopes), field=True))
                elif p.conv == "var" and self.has_dtor(p.type):
                    raise err(d.span, "a `var self` method of a struct with a destructor is not modeled")
                continue
            if p.conv == "var" and self.has_dtor(p.type):
                v = ctx.lookup(p.name)
                if v is not None:
                    ctx.dlive.append(DLive(p.name, v.rust, p.type, len(ctx.scopes)))
        if sig.ret is not None and self.dtor_nested(sig.ret):
            raise err(d.span, f"a result of type {sig.ret} (holding values with destructors) is not modeled")

    def dl_moved(self, e: A.Transfer, ctx: Ctx) -> None:
        """`x^` / `self.f^`: the value moves on, without its destructor."""
        v = e.value
        for ent in list(ctx.dlive):
            if (not ent.field and isinstance(v, A.Name) and v.id == ent.name) or (
                    ent.field and isinstance(v, A.Attribute) and isinstance(v.value, A.Name)
                    and v.value.id == "self" and v.attr == ent.name):
                if ctx.dloop and ent.depth < ctx.dloop[-1]:
                    raise err(e.span, "moving a value with a destructor declared outside the loop")
                ctx.dlive.remove(ent)

    # ---- callee conventions (for which arguments a call consumes)

    def _dl_decls(self, e: A.Call, ctx: Ctx) -> Optional[tuple[Optional[str], list[A.Param], bool]]:
        """(receiver convention, parameters, is a user call) of a call to a program function, method or
        constructor; None when the callee is not the program's (a builtin or stdlib call); raises when the
        overloads disagree on how they take a value with a destructor."""
        f = e.func
        decls: list[A.FuncDef] = []
        recv_conv: Optional[str] = None
        if isinstance(f, A.Name) and ctx.lookup(f.id) is None:
            if f.id in self.structs or f.id in self.generic_structs_names():
                sname = f.id
                info = self.structs.get(sname)
                sd = info.decl if info is not None else self.struct_decl(sname)
                inits = [m for m in sd.methods if m.name == "__init__"] if sd is not None else []
                if not inits:
                    # the field-wise initializer takes every field as an owned (`var`) argument
                    return None, [A.Param(fd.name, "var", fd.type, None, fd.span) for fd in (sd.fields if sd else [])], True
                decls = inits
            else:
                decls = [x for x in self.m.decls if isinstance(x, A.FuncDef) and x.name == f.id]
                if not decls:
                    return None
        elif isinstance(f, A.Attribute):
            rt = self.peek_type(f.value, ctx)
            if rt is None or rt.kind != "struct" or rt.name not in self.structs:
                return None
            sd = self.structs[rt.name].decl
            decls = [m for m in sd.methods if m.name == f.attr]
            if not decls:
                return None
            recv_conv = decls[0].self_convention or "read"
        else:
            return None
        sigs = [[p.convention for p in d_.params] for d_ in decls]
        if len(decls) > 1 and (len(set(map(tuple, sigs))) > 1 or len({d_.self_convention for d_ in decls}) > 1):
            if any(self.has_dtor(self.peek_type(a, ctx) or UNIT) for a in [*e.args, *[v for _, v in e.kwargs]]):
                raise err(e.span, "an overloaded call taking a value with a destructor (which overload consumes it "
                                  "is not modeled)")
        return recv_conv, decls[0].params, True

    def generic_structs_names(self) -> set[str]:
        return {x.name for x in self.m.decls if isinstance(x, A.StructDef)}

    def struct_decl(self, name: str) -> Optional[A.StructDef]:
        return next((x for x in self.m.decls if isinstance(x, A.StructDef) and x.name == name), None)

    # ---- statements

    COMPOUND = (A.If, A.For, A.While, A.Try, A.With, A.Match) if hasattr(A, "Match") else (A.If, A.For, A.While, A.Try, A.With)

    def dl_stmt(self, s: A.Stmt, rest: list[A.Stmt], ctx: Ctx) -> None:
        sp = s.span
        depth = len(ctx.scopes)
        if isinstance(s, (A.If, A.For, A.While, A.Try, A.With)) or type(s).__name__ in ("Match", "ComptimeIf", "ComptimeFor"):
            if isinstance(s, A.If):
                pre, test = self._dl_anf_expr(s.test, [replace(s, test=A.BoolLit(sp, True))] + rest, ctx)
                s = replace(s, test=test)
            dying = [e for e in ctx.dlive if self._dl_mentions(e, s) and not self._dl_live_after(e, ctx, rest)]
            if dying and isinstance(s, A.If) and not s.orelse:
                s = replace(s, orelse=[A.Pass(sp)])  # the implicit `else` destroys them too
            if dying and isinstance(s, A.Try):
                # `try: x^.consume() ...`: the value is consumed by the try body's first statement on every path
                first = s.body[0] if s.body else None
                for e in dying:
                    moved: list[bool] = []
                    A.transform(first, lambda x: moved.append(True) if isinstance(x, A.Transfer) and (
                        isinstance(x.value, A.Name) and not e.field and x.value.id == e.name) else None)
                    if not moved:
                        raise err(sp, f"a value with a destructor (`{e.name}`) whose last use is inside `try`")
                    ctx.dlive.remove(e)
                dying = []
            if dying and not isinstance(s, (A.If, A.For, A.While)):
                raise err(sp, f"a value with a destructor (`{dying[0].name}`) whose last use is inside this statement")
            loop = isinstance(s, (A.For, A.While))
            if isinstance(s, A.For):
                for e in ctx.dlive:
                    if self._dl_mentions(e, s.iter) and not self._dl_mentions(e, [s.body, s.orelse]) \
                            and not self._dl_live_after(e, ctx, rest):
                        raise err(sp, f"a value with a destructor (`{e.name}`) last used in a loop's iterable")
            ctx.dcont.append((depth, rest))
            if loop:
                ctx.dcont.append((depth, [s]))
                ctx.dloop.append(depth + 1)
            try:
                self.stmt(s, ctx)
            finally:
                if loop:
                    ctx.dloop.pop()
                    ctx.dcont.pop()
                ctx.dcont.pop()
            dead = [e for e in ctx.dlive if not self._dl_live_after(e, ctx, rest)]
            if isinstance(s, A.If) or type(s).__name__ == "ComptimeIf":
                for e in dead:
                    if self._dl_mentions(e, s):
                        ctx.dlive.remove(e)  # destroyed in every branch
                dead = [e for e in ctx.dlive if not self._dl_live_after(e, ctx, rest)]
            self._dl_drop(dead, ctx, sp)
            return
        if isinstance(s, A.Return):
            self._dl_return(s, ctx)
            return
        if isinstance(s, (A.Break, A.Continue)):
            if ctx.dloop and any(e.depth >= ctx.dloop[-1] for e in ctx.dlive):
                raise err(sp, "`break`/`continue` while a value with a destructor declared in the loop is live")
            self.stmt(s, ctx)
            return
        if isinstance(s, A.Raise):
            self.stmt(s, ctx)  # (the error path destroys the live values: `propagate`)
            return
        seq_pre, s2 = self._dl_anf(s, rest, ctx)
        if s2 is None:
            return
        self._dl_simple(s2, ctx, rest)
        self._dl_drop([e for e in ctx.dlive if not self._dl_live_after(e, ctx, rest)], ctx, sp)

    def _dl_simple(self, s: A.Stmt, ctx: Ctx, rest: Optional[list] = None) -> None:
        """A statement without blocks of its own. Blocks the translation makes inside it (a desugared assertion's
        `raise` branch, a loop of a library operation) see it and what runs after it as their continuation, so no
        value it uses is destroyed inside them."""
        ctx.dcont.append((len(ctx.scopes), [s] + list(rest or [])))
        try:
            self._dl_simple1(s, ctx)
        finally:
            ctx.dcont.pop()

    def _dl_simple1(self, s: A.Stmt, ctx: Ctx) -> None:
        sp = s.span
        for ent in ctx.dlive:
            caps: list[bool] = []
            A.transform(s, lambda x: caps.append(True) if isinstance(x, A.Lambda) and self._dl_mentions(ent, x)
                        else None, lambda y: caps.append(True) if isinstance(y, A.NestedDef)
                        and self._dl_mentions(ent, y) else None)
            if caps:
                raise err(sp, f"a closure using `{ent.name}`, a value with a destructor (its lifetime through the "
                              "closure is not modeled)")
        if isinstance(s, A.Discard) and isinstance(s.value, A.Name) and any(
                e.name == s.value.id and not e.field for e in ctx.dlive):
            return  # `_ = x`: a last use (the destructor runs right after this statement)
        if isinstance(s, A.ExprStmt) and isinstance(s.value, A.Name):
            return
        if isinstance(s, A.VarDecl) and s.value is None and s.type is not None:
            t = self.resolve_type(s.type)
            if self.has_dtor(t) or self.dtor_nested(t):
                raise err(sp, "a value with a destructor declared without a value")
        if isinstance(s, A.Assign) and isinstance(s.target, A.Name):
            if any(e.name == s.target.id and not e.field for e in ctx.dlive):
                raise err(sp, f"reassigning `{s.target.id}` while its value (with a destructor) is live")
        if isinstance(s, (A.Assign, A.AugAssign)) and not isinstance(s.target, A.Name):
            tt = self.peek_type(s.target, ctx)
            if tt is not None and (self.has_dtor(tt) or self.dtor_nested(tt)) and not (
                    ctx.init is not None and isinstance(s.target, A.Attribute) and isinstance(s.target.value, A.Name)
                    and s.target.value.id == "self"):
                raise err(sp, "replacing a field or element whose value has a destructor")
        self.stmt(s, ctx)
        if isinstance(s, A.VarDecl):
            self._dl_register(s.name, ctx, sp)
        elif isinstance(s, A.Assign) and isinstance(s.target, A.Name):
            v = ctx.lookup(s.target.id)
            if v is not None and self.has_dtor(v.type):
                self._dl_register(s.target.id, ctx, sp)

    def _dl_return(self, s: A.Return, ctx: Ctx) -> None:
        sp = s.span
        sig = ctx.sig
        v = s.value
        if ctx.dlive and any(f.finally_ for f in ctx.try_stack):
            raise err(sp, "`return` through `finally` while values with destructors are live")
        if v is None:
            self._dl_drop_lines_now(ctx, sp)
            self.stmt(s, ctx)
            return
        if isinstance(v, A.Name) and any(e.name == v.id and not e.field for e in ctx.dlive):
            raise err(sp, f"`return {v.id}` of a value with a destructor: write `return {v.id}^`")
        if isinstance(v, A.Transfer) and isinstance(v.value, A.Name):
            self.dl_moved(v, ctx)
            self._dl_drop_lines_now(ctx, sp)
            self.stmt(s, ctx)
            return
        _, v2 = self._dl_anf_expr(v, [], ctx, cons="bind")
        if not ctx.dlive:
            self.stmt(replace(s, value=v2), ctx)
            return
        if sig is not None and sig.decl.ret is None and (sig.ret == UNIT or sig.ret is None):
            self.stmt(A.ExprStmt(sp, v2), ctx)  # `return f()` of nothing (a lambda's body)
            self._dl_drop_lines_now(ctx, sp)
            self.stmt(A.Return(sp, None), ctx)
            return
        if sig is None or sig.decl.ret is None:
            raise err(sp, "`return value` while values with destructors are live")
        rv = ctx.fresh("m2v_rv")
        self.stmt(A.VarDecl(sp, rv, sig.decl.ret, v2), ctx)
        self._dl_drop_lines_now(ctx, sp)
        self.stmt(A.Return(sp, A.Transfer(sp, A.Name(sp, rv))), ctx)

    def _dl_drop_lines_now(self, ctx: Ctx, sp: Span) -> None:
        for ln in self._dl_drop_lines(ctx, -1, sp):
            self.line(ln, sp)
        ctx.dlive.clear()

    # ---- hoisting calls in evaluation order (A-normal form for the calls that matter)

    def _dl_anf(self, s: A.Stmt, rest: list[A.Stmt], ctx: Ctx) -> tuple[list, Optional[A.Stmt]]:
        """Emits the hoisted temporaries of `s` (each followed by the destructor calls it makes due); returns the
        rewritten statement, or None when nothing is left of it."""
        if isinstance(s, (A.VarDecl, A.Assign)) and s.value is not None and not getattr(s, "is_ref", False):
            pre, v = self._dl_anf_expr(s.value, [replace(s, value=A.BoolLit(s.span, True))] + rest, ctx, cons="bind")
            return pre, replace(s, value=v)
        if isinstance(s, (A.ExprStmt, A.Discard)):
            if isinstance(s.value, A.Name):
                return [], s
            pre, v = self._dl_anf_expr(s.value, rest, ctx, cons="temp")
            return pre, (None if isinstance(v, A.Name) and isinstance(s, A.ExprStmt) else replace(s, value=v))
        return [], s

    def _dl_anf_expr(self, e: A.Expr, after: list, ctx: Ctx, cons: str = "temp") -> tuple[list, A.Expr]:
        """`after`: what runs after this expression (for which values die in it)."""
        st = {"effect": False, "root": e}
        alias: dict[int, int] = {}
        saved_skip, self._dl_skip = self._dl_skip, dict(self._dl_skip)

        def no_hoist_zone(x: A.Expr) -> A.Expr:
            # conditionally evaluated parts: a temporary with a destructor there is rejected
            def chk(y: A.Expr) -> None:
                if isinstance(y, A.Call) and self._dl_decls_safe(y, ctx) is not None:
                    t_ = self.peek_type(y, ctx)
                    if t_ is not None and self.has_dtor(t_):
                        raise err(y.span, "a temporary with a destructor in a conditionally evaluated expression")
                return None
            A.transform(x, chk)
            return x

        def h(x: A.Expr, c: str) -> A.Expr:
            if isinstance(x, (A.BoolOp,)):
                vals = [h(x.values[0], "temp")] + [no_hoist_zone(v) for v in x.values[1:]]
                return replace(x, values=vals)
            if isinstance(x, A.IfExp):
                return replace(x, test=h(x.test, "temp"), body=no_hoist_zone(x.body), orelse=no_hoist_zone(x.orelse))
            if isinstance(x, (A.Lambda,)) or type(x).__name__ in ("ListComp", "DictComp", "SetComp", "GenExp", "Comprehension"):
                return no_hoist_zone(x)
            if isinstance(x, A.Transfer):
                return x
            if isinstance(x, A.BinOp):
                lt = self.peek_type(x.left, ctx)
                dn = self.BIN_DUNDERS.get(x.op)
                if dn is not None and lt is not None and lt.kind == "struct" and lt.name in self.structs \
                        and dn in self.structs[lt.name].methods:
                    call_ = A.Call(x.span, A.Attribute(x.span, x.left, dn), [x.right])
                    alias[id(call_)] = id(x)
                    return h(call_, c)
            if isinstance(x, A.Call):
                effect_before = st["effect"]
                info = self._dl_decls_safe(x, ctx)
                f = x.func
                if info is not None and isinstance(f, A.Attribute):
                    rc = "consume" if info[0] in ("deinit", "var") else "temp"
                    f = replace(f, value=h(f.value, rc))
                elif isinstance(f, A.Attribute):
                    f = replace(f, value=h(f.value, "temp"))
                params = info[1] if info is not None else []
                pos = [p for p in params if p.name != "self" and p.kind != "kwonly"]
                args = []
                for k, a in enumerate(x.args):
                    pc = pos[k].convention if k < len(pos) else "read"
                    args.append(h(a, "owned" if pc in ("var", "deinit") else "temp"))
                kws = []
                for kn, kv in x.kwargs:
                    pm = next((p for p in params if p.name == kn), None)
                    kws.append((kn, h(kv, "owned" if pm is not None and pm.convention in ("var", "deinit") else "temp")))
                x2 = replace(x, func=f, args=args, kwargs=kws)
                if info is None and any(self.has_dtor(self.peek_type(a, ctx) or UNIT) for a in args
                                        if not isinstance(a, (A.Name, A.Transfer))):
                    raise err(x.span, "a temporary with a destructor passed to a call whose argument conventions "
                                      "are not known")
                rt = self.peek_type(x2, ctx)
                d_res = rt is not None and self.has_dtor(rt)
                if d_res and c != "temp":
                    self._dl_accounted.add((x.span.line, x.span.col))  # bound, moved into a callee or consumed
                direct = [a for a in [*(([f.value]) if isinstance(f, A.Attribute) else []), *args]
                          if isinstance(a, A.Name)]
                dying = [d_ for d_ in ctx.dlive if not d_.field and any(a.id == d_.name for a in direct)
                         and not self._dl_live_after(d_, ctx, after)]
                need = (d_res and c == "temp") or (bool(dying) and x is not st["root"] and info is not None)
                if not need:
                    if not self.effect_free_call(x2, ctx):
                        st["effect"] = True
                    return x2
                if effect_before:
                    raise err(x.span, "a call whose temporaries or arguments are destroyed mid-statement, after an "
                                      "earlier call with effects in the same statement (the order is not modeled)")
                st["effect"] = False  # (its arguments' effects run in the hoisted statement, in order)
                t = ctx.fresh("m2v_dt")
                self._dl_skip[id(x)] = t
                if id(x) in alias:
                    self._dl_skip[alias[id(x)]] = t
                self._dl_accounted.add((x.span.line, x.span.col))
                self._dl_simple(A.VarDecl(x.span, t, None, x2), ctx, [st["root"]] + after)
                self._dl_drop([d_ for d_ in ctx.dlive if not self._dl_live_after(d_, ctx, [st["root"]] + after)],
                              ctx, x.span)
                return A.Name(x.span, t)
            # other expressions: children in evaluation order
            changes = {}
            for fl in x.__dataclass_fields__:
                v = getattr(x, fl)
                if isinstance(v, A.Expr):
                    nv = h(v, "temp")
                    if nv is not v:
                        changes[fl] = nv
                elif isinstance(v, list) and v and all(isinstance(y, A.Expr) for y in v):
                    nl = [h(y, "temp") for y in v]
                    if any(a is not b for a, b in zip(nl, v)):
                        changes[fl] = nl
            return replace(x, **changes) if changes else x

        try:
            out = h(e, cons)
        finally:
            self._dl_skip = saved_skip
        return [], out

    def _dl_decls_safe(self, e: A.Call, ctx: Ctx):
        try:
            return self._dl_decls(e, ctx)
        except TranslateError:
            raise

    def block(self, stmts: list[A.Stmt], ctx: Ctx) -> None:
        ctx.scopes.append({})
        ctx.cvals.append({})
        ctx.block_depth += 1
        ctx.ref_frozen.append([])
        ctx.ref_binds.append([])
        freed0 = set(ctx.freed)
        dl = self.dtor_active(ctx)
        dl0 = list(ctx.dlive)
        try:
            if dl and ctx.dlive:
                # values declared outside that this block (and what runs after it) never uses: destroyed first
                self._dl_drop([e for e in ctx.dlive if not self._dl_live_after(e, ctx, stmts)], ctx,
                              stmts[0].span if stmts else Span(self.m.file, 1, 0), start=True)
            for k, s in enumerate(stmts):
                before = set(ctx.pending)
                if dl:
                    self.dl_stmt(s, stmts[k + 1:], ctx)
                else:
                    self.stmt(s, ctx)
                if ctx.ref_binds[-1]:
                    self.release_dead_refs(stmts, k, ctx)
                if not ctx.in_spec:
                    for cid in before - set(ctx.pending):
                        self.check_keepalive(cid, stmts[k + 1:], s.span)
                if isinstance(s, A.ComptimeIf) and not ctx.in_spec and self.taken_branch_returns(s):
                    break  # the rest is dead code in this instance (Mojo does not instantiate it either)
            for cid, (_, _, what) in ctx.pending.items():
                if self.coro_depth.get(cid) == ctx.block_depth and not ctx.in_spec:
                    raise err(stmts[-1].span if stmts else Span(self.m.file, 1, 0),
                              f"{what} is never awaited/joined in the block that created it")
            if stmts and isinstance(stmts[-1], (A.Raise, A.Return, A.Break, A.Continue)):
                # control leaves the block: what it deallocated is still allocated on the paths after it
                ctx.freed.intersection_update(freed0)
            elif dl:
                left = [e for e in ctx.dlive if e.depth >= len(ctx.scopes)]
                if left:
                    raise err(stmts[-1].span if stmts else Span(self.m.file, 1, 0),
                              f"the destruction point of `{left[0].name}` is not modeled")
        finally:
            if dl:
                ctx.dlive[:] = dl0  # (a sibling branch starts from the same live values)
            for r in ctx.ref_frozen.pop():
                ctx.frozen.discard(r)
                ctx.placeref_roots.discard(r)
            ctx.ref_binds.pop()
            ctx.block_depth -= 1
            ctx.cvals.pop()
            ctx.scopes.pop()

    @staticmethod
    def _mentions(x: object, names: set[str]) -> bool:
        """Whether `x` mentions any of `names`."""
        found: set[str] = set()
        StatementsMixin._names_in(x, found)
        return bool(found & names)

    @staticmethod
    def _names_in(x: object, out: set[str], inside_fn: bool = False, fn_out: Optional[set[str]] = None) -> None:
        """Every name `x` mentions (in `out`), and those inside nested functions and lambdas (in `fn_out`)."""
        if isinstance(x, A.Name):
            out.add(x.id)
            if inside_fn and fn_out is not None:
                fn_out.add(x.id)
        elif isinstance(x, A.TypeRef) and x.name:
            out.add(x.name.split(".")[0])
        if isinstance(x, (list, tuple)):
            for y in x:
                StatementsMixin._names_in(y, out, inside_fn, fn_out)
        elif hasattr(x, "__dataclass_fields__") and not isinstance(x, Span):
            inner = inside_fn or isinstance(x, (A.NestedDef, A.Lambda))
            for f in x.__dataclass_fields__:
                StatementsMixin._names_in(getattr(x, f), out, inner, fn_out)

    def release_dead_refs(self, stmts: list[A.Stmt], k: int, ctx: Ctx) -> None:
        """A `ref` binding's borrow ends at its last use (Mojo's ASAP rule): once no later statement of its block
        names the binding, and no nested function or lambda of the block does (a capture may be called later), the
        root it froze may be mutated again. The binding is dropped from scope, so nothing can read it after."""
        later: set[str] = set()
        captured: set[str] = set()
        self._names_in(stmts[k + 1:], later)
        self._names_in(stmts, set(), False, captured)
        keep = []
        for name, root in ctx.ref_binds[-1]:
            if name in later or name in captured:
                keep.append((name, root))
                continue
            ctx.frozen.discard(root)
            ctx.placeref_roots.discard(root)
            if root in ctx.ref_frozen[-1]:
                ctx.ref_frozen[-1].remove(root)
            ctx.scopes[-1].pop(name, None)
        ctx.ref_binds[-1] = keep

    @staticmethod
    def _place_indices(e: A.Expr) -> list[A.Expr]:
        out: list[A.Expr] = []
        while isinstance(e, (A.Attribute, A.Subscript)):
            if isinstance(e, A.Subscript):
                out.extend(e.index)
            e = e.value
        return out

    def ref_decl(self, s: A.VarDecl, ctx: Ctx) -> None:
        """`ref x = place`: an alias of the place. The place's root variable is frozen (no mutation) for the rest
        of the block, so reading through the alias always equals reading the place: a copy for trivially
        copyable values, a shared reference otherwise. Writing through the alias is not supported."""
        sp = s.span
        if ctx.mode != "exec":
            raise err(sp, "`ref` binding in a @proof function")
        root = s.value
        cont, idx_e = None, None
        if isinstance(root, A.Call) and isinstance(root.func, A.Attribute) and root.func.attr in ("unsafe_get", "__getitem__") \
                and self.is_span_expr(root.func.value, ctx) and len(root.args) == 1:
            cont, idx_e = root.func.value, root.args[0]
        elif isinstance(root, A.Subscript) and root.kw is None and len(root.index) == 1 \
                and not isinstance(root.index[0], A.Slice) and self.is_span_expr(root.value, ctx):
            cont, idx_e = root.value, root.index[0]
        if cont is not None:
            # `ref x = s[i]` / `ref x = s.unsafe_get(i)`: an alias of one element of the span's base; reads and
            # writes of `x` go to the base (the index must be inside the window, as Mojo requires)
            r = self.span_of(cont, ctx)
            assert r is not None
            ic = self.span_int(idx_e, ctx)
            iv = ctx.fresh("ri")
            self.line(f"let {iv}: i64 = {ic};", sp)
            self.line(f"let _ = {self.span_getter(r)}({self.span_base_exec(r, ctx, False, sp)}, {r.off}, {r.len}, {iv});", sp)
            v = Var(rname(s.name), r.et, "spanref", mutable=r.mut)
            setattr(v, "elem", (r, iv))
            ctx.declare(s.name, v)
            return
        while isinstance(root, (A.Attribute, A.Subscript)):
            root = root.value
        if not isinstance(root, A.Name) or ctx.lookup(root.id) is None:
            raise err(sp, "`ref x = ...` must bind a variable, field or element")
        rv = ctx.lookup(root.id)
        if rv is not None and rv.mutable and rv.conv in ("local", "mut", "var") and self._is_place(s.value) \
                and all(isinstance(i, (A.IntLit, A.Name)) and (not isinstance(i, A.Name) or (
                    ctx.lookup(i.id) is not None and not ctx.lookup(i.id).mutable))
                        for x in [s.value] for i in self._place_indices(s.value)):
            # a mutable root: `x` is an alias of the place (its indices are immutable), read and written through
            # it; the root is frozen, so nothing else changes the place while the alias is live
            code, t = self.expr(s.value, ctx)  # bounds obligations happen here, as in Mojo
            self.line(f"let _ = &{code};" if not self.is_copy_type(t) else f"let _ = {code};", sp)
            v = Var(rname(s.name), t, "placeref", mutable=True)
            setattr(v, "place", s.value)
            setattr(v, "root", root.id)
            ctx.declare(s.name, v)
            if root.id not in ctx.frozen:
                ctx.frozen.add(root.id)
                ctx.ref_frozen[-1].append(root.id)
                ctx.placeref_roots.add(root.id)  # (frozen only by a place alias: element writes stay allowed)
                ctx.ref_binds[-1].append((s.name, root.id))
            return
        code, t = self.expr(s.value, ctx)  # bounds obligations happen here, as in Mojo
        name = rname(s.name)
        if self.is_copy_type(t):
            self.line(f"let {name}: {t.rust()} = {code};", sp)
            ctx.declare(s.name, Var(name, t, "loopvar", mutable=False))
        else:
            self.line(f"let {name}: &{t.rust()} = &{code};", sp)
            ctx.declare(s.name, Var(name, t, "read", mutable=False))
        if root.id not in ctx.frozen:
            ctx.frozen.add(root.id)
            ctx.ref_frozen[-1].append(root.id)
            ctx.ref_binds[-1].append((s.name, root.id))

    def stmt(self, s: A.Stmt, ctx: Ctx) -> None:
        sp = s.span
        if apilog.LOG and not self._peeking and not ctx.in_spec:
            self.log_stmt(s, ctx)
        if isinstance(s, A.VarDecl) and isinstance(s.value, A.Call) and isinstance(s.value.func, A.Name) \
                and s.value.func.id == "alloc" and self.memory_imported and ctx.lookup("alloc") is None \
                and self.function_bitcasts(ctx):
            # a function that reinterprets memory (`unsafe_bitcast`): its allocations are untracked memory, which can
            # hold bytes read back as wider integers (the region model has one element type per allocation)
            s = replace(s, value=A.Call(sp, A.Attribute(sp, s.value, "unsafe_leak"), []))
        if self.uses_reflect and not isinstance(s, (A.NestedDef, A.ComptimeFor)):
            s = A.transform(s, self.reflect_rewrite)  # field reflection with known indices, as plain code
        if isinstance(s, A.VarDecl) and s.is_ref and isinstance(s.value, A.Call) and isinstance(s.value.func, A.Name) \
                and s.value.func.id == "global_constant" and ctx.lookup("global_constant") is None \
                and "global_constant" not in self.fns and len(s.value.params) == 1 and not s.value.args \
                and isinstance(s.value.params[0], A.Name):
            # `ref t = global_constant[values]()`: a read-only reference to the comptime value; a binding that is
            # never written behaves the same as the materialized value
            self.stmt(A.VarDecl(sp, s.name, None, s.value.params[0]), ctx)
            v_ = ctx.lookup(s.name)
            if v_ is not None:
                v_.mutable = False
            return
        if isinstance(s, A.Assign) and isinstance(s.target, A.Subscript) and isinstance(s.target.value, A.Name) \
                and len(s.target.index) == 1 and s.target.kw is None and ctx.mode == "exec" and not ctx.in_spec \
                and not isinstance(s.target.index[0], A.Slice):
            vt_ = self.peek_type(s.target.value, ctx)
            if vt_ is not None and (vt_.is_int or vt_ == BOOL or vt_.kind == "float"):
                # `x[i] = v` on a scalar (a one-lane SIMD): lane 0 is the whole value; another index is an
                # out-of-bounds obligation
                idx = s.target.index[0]
                ic, it = self.expr(idx, ctx, want=INT)
                self.line(f"proof {{ assert(({ic}) as int == 0); }}", sp)
                self.stmt(A.Assign(sp, s.target.value, s.value), ctx)
                return
        if isinstance(s, (A.Assign, A.AugAssign)) and isinstance(s.target, A.Subscript) \
                and isinstance(s.target.value, A.Name) and s.target.value.id in ctx.frozen \
                and s.target.value.id in ctx.placeref_roots and len(s.target.index) == 1 \
                and not isinstance(s.target.index[0], A.Slice):
            # `xs[i] = v` while `ref y = xs[j]` is live (Mojo allows it): an alias re-reads its place, so it sees the
            # write; the length is unchanged, so the alias's place stays valid. Other mutations of xs stay rejected.
            r = s.target.value.id
            rt_ = ctx.lookup(r)
            if rt_ is not None and rt_.type.kind in ("list", "array") and self.is_copy_type(rt_.type.args[0]):
                ctx.frozen.discard(r)
                try:
                    self.stmt(s, ctx)
                finally:
                    ctx.frozen.add(r)
                return
        if isinstance(s, A.AugAssign) and ctx.mode == "exec" and not ctx.in_spec and s.op in self.SET_INPLACE:
            tt = self.peek_type(s.target, ctx)
            if tt is not None and tt.kind == "set":
                # `a |= b` and the others: Set's in-place methods (`__ior__` is `update`, ...)
                self.stmt(A.ExprStmt(sp, A.Call(sp, A.Attribute(sp, s.target, self.SET_INPLACE[s.op]), [s.value])), ctx)
                return
        if isinstance(s, A.AugAssign) and ctx.mode == "exec" and not ctx.in_spec and s.op in self.BIN_DUNDERS:
            tt = self.peek_type(s.target, ctx)
            if tt is not None and tt.kind == "struct" and tt.name in self.structs:
                info = self.structs[tt.name]
                idn = "__i" + self.BIN_DUNDERS[s.op][2:]
                if idn in info.methods:
                    # `a += b` with `__iadd__`: Mojo calls it (in place), not `__add__`
                    self.stmt(A.ExprStmt(sp, A.Call(sp, A.Attribute(sp, s.target, idn), [s.value])), ctx)
                    return
                raise err(sp, f"`{s.op}=` on {tt.name} without `{idn}` (Mojo does not fall back to the binary "
                              f"operator)")
        if self.arc_imported and ctx.mode != "proof" and not ctx.in_spec and self.arc_stmt(s, ctx):
            return
        if ctx.mode == "proof" and isinstance(s, (A.Assign, A.AugAssign)) and isinstance(s.target, A.Attribute) \
                and isinstance(s.target.value, A.Name):
            tv = ctx.lookup(s.target.value.id)
            if tv is not None and tv.type.kind == "token" and tv.type.name in self.tokens:
                # a token method updating its ghost field (`tracked &mut self`)
                if not tv.mutable:
                    raise err(sp, "assigning a field of a read-only token")
                ft = dict(self.tokens[tv.type.name].fields).get(s.target.attr)
                if ft is None or ft.kind == "token":
                    raise err(sp, f"assigning `{s.target.attr}` of `{tv.type.name}`")
                value = s.value if isinstance(s, A.Assign) else A.BinOp(sp, s.op, s.target, s.value)
                code = self.spec_coerce(value, ctx, ft) if ft.is_integral else self.cond(value, ctx)
                self.line(f"{tv.rust}.{rname(s.target.attr)} = {code};", sp)
                return
        if ctx.mode == "proof":
            # proof code has only ghost values: `var x = e`, `x = e` and `x += e` are ghost statements
            if isinstance(s, A.VarDecl) and s.value is not None:
                value = s.value
                if s.type is not None:
                    dt = self.resolve_type(s.type)
                    if dt.is_int:
                        value = A.Call(sp, A.Name(sp, dt.name), [value], [])  # typed: `UInt8(e)`
                    elif dt.kind == "optional" and s.type.args and not s.type.args[0].args:
                        # typed Optional: `var o: Optional[T] = None` / `= v`
                        value = A.Call(sp, A.Name(sp, "Optional"), [value], [],
                                       params=[A.Name(sp, s.type.args[0].name)])
                self.stmt(A.SpecStmt(sp, "ghost", [value], target=s.name, is_decl=True), ctx)
                return
            if isinstance(s, A.VarDecl) and s.value is None and s.type is not None and not s.is_ref:
                # `var x: T` then `x = e`: the ghost local is declared at its first assignment
                uv = Var(rname(s.name), self.resolve_type(s.type), "local")
                setattr(uv, "proof_decl", s)
                ctx.declare(s.name, uv)
                return
            if isinstance(s, A.Assign) and isinstance(s.target, A.Name):
                pv = ctx.lookup(s.target.id)
                if pv is not None and getattr(pv, "proof_decl", None) is not None:
                    d0 = getattr(pv, "proof_decl")
                    self.stmt(A.VarDecl(sp, d0.name, d0.type, s.value), ctx)
                    return
                value = s.value
                if pv is not None and pv.conv == "ghost" and pv.type.is_int and isinstance(value, A.IntLit):
                    value = A.Call(sp, A.Name(sp, pv.type.name), [value], [])  # a literal at the ghost's type
                self.stmt(A.SpecStmt(sp, "ghost", [value], target=s.target.id), ctx)
                return
            if isinstance(s, A.AugAssign) and isinstance(s.target, A.Name):
                v = ctx.lookup(s.target.id)
                value: A.Expr = A.BinOp(sp, s.op, s.target, s.value)
                if v is not None and v.type.is_int:
                    value = A.Call(sp, A.Name(sp, v.type.name), [value], [])
                self.stmt(A.SpecStmt(sp, "ghost", [value], target=s.target.id), ctx)
                return
        if isinstance(s, (A.Assign, A.AugAssign)) and isinstance(s.target, A.Name):
            av = ctx.lookup(s.target.id)
            if av is not None and av.conv == "placeref":
                root = getattr(av, "root")
                was = root in ctx.frozen
                ctx.frozen.discard(root)  # a write through the alias is the one mutation allowed
                try:
                    self.stmt(replace(s, target=getattr(av, "place")), ctx)
                finally:
                    if was:
                        ctx.frozen.add(root)
                return
        if isinstance(s, A.VarDecl) and not s.is_ref and s.value is not None and ctx.mode == "exec":
            place = self.ptr_alias_place(s.value, ctx)
            if place is not None:
                # `var p = Pointer(to=x)` (or a copy of such a p): an alias of the place; `p[]` reads and writes it
                code, t = self.expr(place, ctx)
                v = Var(rname(s.name), t, "ptralias", mutable=False)
                setattr(v, "place", place)
                ctx.declare(s.name, v)
                return
        if isinstance(s, (A.Assign, A.AugAssign)) and isinstance(s.target, A.Subscript) and not s.target.index:
            pv = ctx.lookup(s.target.value.id) if isinstance(s.target.value, A.Name) else None
            if pv is not None and pv.conv == "ptralias":
                self.stmt(replace(s, target=getattr(pv, "place")), ctx)  # `p[] = v`: a write of the place
                return
            if (pv is None or pv.conv != "ptralias") and self.owned_deref(s.target.value, ctx):
                self.stmt(replace(s, target=s.target.value), ctx)  # `p[] = v` of an OwnedPointer
                return
        if isinstance(s, A.VarDecl) and s.is_ref:
            pl = self.ref_call_of(s.value, ctx) if s.value is not None else None
            if pl is not None:
                for ln, lsp in ctx.pre:
                    self.line(ln, lsp or sp)
                ctx.pre = []
                s = replace(s, value=pl)  # `ref x = f(...)` of a ref-returning f: the place it names
            self.ref_decl(s, ctx)
            return
        if isinstance(s, A.VarDecl) and s.type is None and not s.is_ref and isinstance(s.value, A.Lambda) \
                and s.value.metaparams and ctx.mode == "exec":
            # `var inc = lambda [T: Intable](x: T) -> Int: ...`: a generic nested function
            lam = s.value
            convs = lam.convs or ["read"] * len(lam.params)
            params = [A.Param(n, c, t, None, lam.span) for (n, t), c in zip(lam.params, convs)]
            fd = A.FuncDef(s.name, params, lam.ret, False, None, [A.Return(lam.span, lam.body)], A.FuncSpecs(), [],
                           lam.span, metaparams=list(lam.metaparams), captures=lam.captures or [])
            self.nested_def(A.NestedDef(sp, fd), ctx)
            return
        if isinstance(s, A.VarDecl) and s.type is None and not s.is_ref and isinstance(s.value, A.Name) \
                and ctx.mode == "exec":
            fv = ctx.lookup(s.value.id)
            if fv is not None and fv.conv == "fnref" and not self.closure_updates_captures(fv.fnref):
                # `var also_tag = tag` of a nested function: another name for the same closure (a closure with
                # `{var^}` captures is Copyable, and a copy calls the same body on the same captured values)
                ctx.declare(s.name, Var(fv.rust, UNIT, "fnref", mutable=False, fnref=fv.fnref))
                return
        if isinstance(s, A.VarDecl):
            if ctx.mode != "exec":
                raise err(sp, "`var` in a @proof function (use ghost values)")
            if s.type is not None and s.type.name == "List" and [a.name for a in s.type.args] == ["m2v_infer"] \
                    and isinstance(s.value, A.ListLit):
                # `var xs: List = [a, b]`: a List of the literal's element type
                et = self.peek_type(s.value.elts[0], ctx)
                if et is None or not (et.is_int or et.kind in ("string", "bool", "float")):
                    raise err(sp, "`List` with a literal of this element type (write List[T])")
                s = replace(s, type=None)
                declared = list_of(STRING if et.kind == "string" else et)
            else:
                declared = self.resolve_type(s.type) if s.type else None
            if s.value is None:
                if declared is None:
                    raise err(sp, "`var x` needs a type or an initializer")
                # Rust cannot follow initialization through the labeled blocks of `try`; Mojo rejects any read of
                # `x` before it is assigned, so an empty placeholder is never observed
                empty = {"string": "MString::empty()", "list": "Vec::new()"}.get(declared.kind) \
                    if declared != WRITER else None
                self.line(f"let mut {rname(s.name)}: {declared.rust()}{' = ' + empty if empty else ''};", sp)
                uv = Var(rname(s.name), declared)
                setattr(uv, "uninit", True)  # may become a ghost local (`x = ghost(e)`)
                ctx.declare(s.name, uv)
                return
            if isinstance(s.value, A.Lambda) and s.value.typed and declared is None and self.reassigned(s.name, ctx) \
                    and s.value.captures in (None, []) and not s.value.metaparams:
                # `var u = lambda ...` assigned again later: a function value of the lambda's type
                lam = s.value
                declared = self.resolve_type(A.TypeRef("def", [t for _, t in lam.params], sp, ret=lam.ret, thin=True,
                                                       raises=lam.raises))
            if isinstance(s.value, A.Lambda) and s.value.typed and not (declared is not None and declared.kind == "thinfn"):
                ctx.declare(s.name, Var(s.name, UNIT, "fnref", mutable=False, fnref=self.lambda_ref(s.value, ctx)))
                return
            if declared is not None and declared.kind == "thinfn" and s.value is not None:
                code, t = self.expr(s.value, ctx, want=declared)
                if t != declared:
                    raise err(sp, f"`{s.name}: {declared}` initialized with {t}")
                self.line(f"let mut {rname(s.name)}: {declared.rust()} = {code};", sp)
                ctx.declare(s.name, Var(rname(s.name), declared))
                return
            if self.token_decl(s, ctx):
                return
            if declared is not None and declared.kind == "span" and isinstance(s.value, A.Name) \
                    and not self.is_span_expr(s.value, ctx):
                s = replace(s, value=A.Call(s.value.span, A.Name(s.value.span, "Span"), [s.value], []))  # implicit
            if self.is_span_expr(s.value, ctx) and not (declared is not None and declared.kind in ("list", "array")):
                self.span_decl(s, ctx, imm=declared is not None and declared.kind == "span" and declared.name == "imm")
                return
            ctx.allow_coro += 1
            try:
                code, t = self.expr(s.value, ctx, want=declared, consume=True)
            finally:
                ctx.allow_coro -= 1
            if declared is not None and declared.kind == "ptr" and t.kind == "ptr":
                declared = t if (t.args == declared.args and (self.ptr_parts(t)[0] or not self.ptr_parts(declared)[0])) \
                    else declared
            if t.kind in ("coro", "task", "taskgroup"):
                v = Var(code, t, t.kind, mutable=False)
                setattr(v, "depth", ctx.block_depth)
                ctx.declare(s.name, v)
                return
            if declared is not None and t != declared:
                raise err(sp, f"cannot initialize `{s.name}: {declared}` with {t}")
            self.line(f"let mut {rname(s.name)}: {t.rust()} = {code};", sp)
            ctx.declare(s.name, Var(rname(s.name), t))
            return
        if isinstance(s, A.VarDeclTuple):
            code, t = self.expr(s.value, ctx, consume=True)
            if t.kind != "tuple" or len(t.args) != len(s.names):
                raise err(sp, f"cannot unpack {t} into {len(s.names)} names")
            tmp = ctx.fresh("t")
            self.line(f"let {tmp}: {t.rust()} = {code};", sp)
            for k, (n, et) in enumerate(zip(s.names, t.args)):
                self.line(f"let mut {rname(n)}: {et.rust()} = {tmp}.{k};", sp)
                ctx.declare(n, Var(rname(n), et))
            return
        if isinstance(s, A.Assign):
            if isinstance(s.target, A.TupleLit):
                self.tuple_assign(s, ctx)
                return
            self.assign(s.target, s.value, ctx, sp)
            return
        if isinstance(s, A.AugAssign):
            root_ = s.target
            while isinstance(root_, A.Attribute):
                root_ = root_.value
            if self.raw_hooks and self.is_raw_deref(root_, ctx) and self.raw_pure(root_.value) \
                    and all(self._effect_free(i) for i in root_.index):
                self.assign(s.target, A.BinOp(sp, s.op, s.target, s.value), ctx, sp)  # through untracked memory
                return
            if isinstance(s.target, A.Subscript) and (s.target.kw == "unsafe_offset" or not s.target.index) \
                    and (self.peek_type(s.target.value, ctx) or UNIT).kind == "ptr" and self._is_place(s.target.value):
                # `p[] += v`: `p[] = p[] + v` (a String element is read, extended and stored back)
                self.assign(s.target, A.BinOp(sp, s.op, s.target, s.value), ctx, sp)
                return
            if s.op == "+" and self.is_str_expr(s.target, ctx):
                place, pt = self.place(s.target, ctx)
                code, t = self.expr(s.value, ctx)
                if pt.kind != "string" or t.kind != "string":
                    raise err(sp, f"`+=` on {pt} and {t}")
                v = ctx.lookup(s.target.id) if isinstance(s.target, A.Name) else None
                dst = v.rust if v is not None and v.conv == "mut" else f"&mut {place}"
                tmp = ctx.fresh("s")
                self.line(f"let {tmp}: MString = {self.copy_or_temp(s.value, code)};", sp)
                self.line(f"mstr_append({dst}, &{tmp});", sp)
                return
            if isinstance(s.target, A.Subscript) and not (
                    self._is_place(s.target.value) and not s.target.kw
                    and (not s.target.index or (len(s.target.index) == 1
                                                and isinstance(s.target.index[0], (A.Name, A.IntLit))))):
                # `xs[i] op= v` is `xs[i] = xs[i] op v` when re-evaluating `xs` and `i` has no effect
                raise err(sp, "augmented assignment to an element with a complex index (bind the index first)")
            self.assign(s.target, A.BinOp(sp, s.op, s.target, s.value), ctx, sp)
            return
        if isinstance(s, (A.If, A.While)):
            run = (lambda st: self.if_stmt(st, ctx)) if isinstance(s, A.If) else (lambda st: self.while_stmt(st, ctx))
            try:
                lines = self.capture(lambda: run(s))
            except TranslateError as ex:
                alt = self.hoisted_condition(s, ex)
                if alt is None:
                    raise
                for st in alt:
                    self.stmt(st, ctx)
                return
            self.put_lines(lines)
            return
        if isinstance(s, A.For):
            self.for_stmt(s, ctx)
            return
        if isinstance(s, A.Return):
            self.return_stmt(s, ctx)
            return
        if isinstance(s, A.Break) or isinstance(s, A.Continue):
            word = "break" if isinstance(s, A.Break) else "continue"
            self.no_pending_exit(ctx, sp, f"`{word}`")
            if not ctx.loop_stack:
                raise err(sp, f"`{word}` outside a loop")
            depth = len(ctx.loop_stack)
            frame = ctx.loop_stack[-1]
            crossed = [i for i, f in enumerate(ctx.try_stack) if f.loop_depth == depth]
            if crossed:
                # leaving try/with blocks: run their finally/__exit__ bodies, then jump to the labeled loop
                self.run_finallies(ctx, len(ctx.try_stack), sp, only=set(crossed))
            if isinstance(s, A.Break) and frame.flag:
                self.line(f"{frame.flag} = true;", sp)
            self.line(f"{word} '{frame.label};" if crossed else f"{word};", sp)
            return
        if isinstance(s, A.Pass):
            return
        if isinstance(s, A.ExprStmt) and isinstance(s.value, A.Call) and isinstance(s.value.func, A.Name) \
                and s.value.func.id == "swap" and ctx.lookup("swap") is None and "swap" not in self.fns \
                and "swap" not in self.generic_fns and len(s.value.args) == 2 and not s.value.kwargs:
            # `swap(a, b)` (std.builtin.swap): exchange two places through a temporary
            a, b = s.value.args
            t = self.peek_type(a, ctx)
            if t is None or not self.is_copy_type(t) or self.peek_type(b, ctx) != t:
                raise err(sp, "swap(a, b) of two places of one copyable type")
            tmp = ctx.fresh("swap_t")
            self.block([A.VarDecl(sp, tmp, None, a), A.Assign(sp, a, b), A.Assign(sp, b, A.Name(sp, tmp))], ctx)
            return
        if isinstance(s, A.ExprStmt) and isinstance(s.value, A.Call) and isinstance(s.value.func, A.Name) \
                and s.value.func.id == "sort" and ctx.lookup("sort") is None and not user_defined(self.fns, "sort") \
                and not any(g for g in self.generic_fns.get("sort", []) if "m2v_opaque" not in g.other_decorators) \
                and len(s.value.args) == 1 and not s.value.kwargs and not s.value.params and not ctx.in_spec \
                and (lambda t: t is not None and t.kind == "list" and (t.args[0].is_int and t.args[0].int_info.bits <= 64
                                                                       or t.args[0] == STRING))(
                    self.peek_type(s.value.args[0], ctx)):
            # `sort(xs)` (std.builtin.sort, the default comparison) on a List of integers or Strings: sorted in
            # place (a trusted specification: ordered, and a permutation). Other forms are the opaque prelude sort.
            a = s.value.args[0]
            t = self.peek_type(a, ctx)
            code, _ = self.place(a, ctx)
            fn = "mojo_sort_str" if t.args[0] == STRING else f"mojo_sort_{t.args[0].int_info.rust}"
            self.line(f"{fn}(&mut {code});", sp)
            return
        if isinstance(s, A.ExprStmt) and isinstance(s.value, A.Call) and isinstance(s.value.func, A.Name) \
                and s.value.func.id == "debug_assert" and ctx.lookup("debug_assert") is None \
                and "debug_assert" not in self.fns and s.value.args \
                and all(self._effect_free(a) for a in s.value.args[1:]) \
                and set(dict(s.value.kwargs)) <= {"location"} and not ctx.in_spec:
            # `debug_assert[assert_mode=...](cond, msg...)` (prelude): a proof obligation, like the `assert`
            # statement. Proved, it cannot fire in any mode, whether or not the build checks it.
            c = s.value
            self.stmt(A.SpecStmt(sp, "prove", [c.args[0]]), ctx)
            mode = next((p for p in c.params if isinstance(p, A.KwArg) and p.name == "assert_mode"), None)
            if mode is not None and isinstance(mode.value, A.StrLit) and mode.value.value == "safe":
                # checked in default builds too: unverified runs (differential testing) stop where Mojo does
                msg = c.args[1].value if len(c.args) > 1 and isinstance(c.args[1], A.StrLit) else "assertion failed"
                self.line(f"if !({self.expr(c.args[0], ctx)[0]}) {{ mojo_abort({json.dumps('Assert Error: ' + msg)}); }}",
                          sp)
            return
        if isinstance(s, A.ExprStmt) and isinstance(s.value, A.Lambda) and ctx.mode == "exec":
            return  # a lambda written as a statement: a value nothing uses
        if isinstance(s, A.ExprStmt) and self._is_type_expr(s.value) and ctx.mode == "exec":
            return  # a type written as a statement (`SIMD[DType.float32, 4]`): nothing is evaluated
        if isinstance(s, A.ExprStmt) and isinstance(s.value, A.TupleLit) and ctx.mode == "exec":
            # `(a, b)` or `()` as a statement: its elements are evaluated in order, the tuple is dropped
            for x in s.value.elts:
                self.stmt(A.ExprStmt(sp, x), ctx)
            return
        if isinstance(s, A.ExprStmt):
            d = self.testing_stmt(s.value, ctx)
            if d is not None:
                self.stmt(d, ctx)
                return
            self.expr_stmt(s.value, ctx, sp)
            return
        if isinstance(s, A.Discard) and isinstance(s.value, A.Call) and isinstance(s.value.func, A.Name) \
                and ctx.lookup(s.value.func.id) is None and self.fns.get(s.value.func.id) \
                and all(g.span_view is not None for g in self.fns[s.value.func.id]) \
                and all(self._effect_free(a) for a in s.value.args) and not s.value.kwargs:
            return  # `_ = view(xs)`: a view of an argument, discarded (nothing to evaluate)
        if isinstance(s, A.Discard) and isinstance(s.value, A.Call) and not s.value.kwargs \
                and all(self._effect_free(a) for a in s.value.args):
            saved_pre_ = list(ctx.pre)
            try:
                code, _ = self.expr(s.value, ctx, consume=True)
            except SpanViewUse:
                ctx.pre = saved_pre_
                return  # `_ = view(xs)` of a generic view function: nothing to evaluate
            self.line(f"let _ = {code};", sp)
            return
        if isinstance(s, A.Discard):
            v_ = ctx.lookup(s.value.id) if isinstance(s.value, A.Name) else None
            if v_ is not None and v_.conv in ("ptralias", "placeref"):
                return  # `_ = p` of a pointer to a place (or a `ref` alias): no value to evaluate
            code, _ = self.expr(s.value, ctx, consume=True)
            self.line(f"let _ = {code};", sp)
            return
        if isinstance(s, A.SpecStmt):
            self.spec_stmt(s, ctx)
            return
        if isinstance(s, A.Raise):
            self.raise_stmt(s, ctx)
            return
        if isinstance(s, A.Try):
            self.try_stmt(s, ctx)
            return
        if isinstance(s, A.With):
            d = self.assert_raises_stmt(s, ctx)
            if d is not None:
                self.stmt(d, ctx)
                return
            self.with_stmt(s, ctx)
            return
        if isinstance(s, A.ComptimeIf):
            branch = s.body if self.comptime_bool(s.test) else s.orelse
            self.line("{", sp)
            self.indent += 1
            self.block(branch, ctx)
            self.indent -= 1
            self.line("}")
            return
        if isinstance(s, A.ComptimeFor):
            self.comptime_for(s, ctx)
            return
        if isinstance(s, A.ComptimeMatch):
            self.line("{", sp)
            self.indent += 1
            self.block(self.comptime_case(s), ctx)
            self.indent -= 1
            self.line("}")
            return
        if isinstance(s, A.ComptimeAssert):
            if not self.comptime_bool(s.cond):
                raise err(sp, f"comptime assert failed{': ' + s.msg if s.msg else ''}")
            return
        if isinstance(s, A.ComptimeLocal) and not s.params and s.type is None and isinstance(s.value, A.Attribute) \
                and isinstance(s.value.value, A.Name) and s.value.value.id == "DType" and ctx.lookup("DType") is None:
            # `comptime dtype = DType.int32`: a DType value, bound like a DType parameter (`Scalar[dtype]`)
            b = self.dtype(A.TypeRef(f"DType.{s.value.attr}", [], sp))
            self.tenv = {**self.tenv, s.name: b}
            ctx.cvals[-1][s.name] = b
            return
        if isinstance(s, A.ComptimeLocal) and not s.params and s.type is None and isinstance(s.value, A.Call) \
                and self.fn_name_queries and self.fn_name_query(s.value, ctx) is not None:
            self.tenv = {**self.tenv, s.name: StrConst(self.fn_name_query(s.value, ctx))}  # a compile-time string
            return
        if isinstance(s, A.ComptimeLocal) and not s.params and s.type is None and self.is_host_target(s.value, ctx):
            self.target_names.add(s.name)  # `comptime host = CompilationTarget.current()`
            return
        if isinstance(s, A.ComptimeLocal) and not s.params and s.type is None and isinstance(s.value, A.Lambda) \
                and s.value.typed and s.value.captures in (None, []) and s.value.metaparams:
            # `comptime f = lambda [T: Bound](...): ...`: instantiated where it is used (`f[Basic]`)
            gv = Var(s.name, UNIT, "genlambda", mutable=False)
            setattr(gv, "lam", s.value)
            ctx.declare(s.name, gv)
            return
        if isinstance(s, A.ComptimeLocal) and not s.params and s.type is None and isinstance(s.value, A.Lambda) \
                and s.value.typed and s.value.captures in (None, []) and not s.value.metaparams:
            # `comptime f = lambda ...`: a function known at compile time (it may only use comptime values)
            ctx.declare(s.name, Var(s.name, UNIT, "fnref", mutable=False, fnref=self.lambda_ref(s.value, ctx)))
            return
        if isinstance(s, A.ComptimeLocal) and not s.params and s.type is None and isinstance(s.value, A.BinOp) \
                and s.value.op == "&" and self._trait_names(s.value) is not None:
            # a local trait alias (`comptime Usable = Copyable & Deinitable`): one meaning per name, as module ones
            names = self._trait_names(s.value)
            if self.trait_aliases.get(s.name, names) != names or ctx.lookup(s.name) is not None:
                raise err(sp, f"trait alias `{s.name}` reuses a name")
            self.trait_aliases[s.name] = names  # type: ignore[assignment]
            return
        if isinstance(s, A.ComptimeLocal) and not s.params and s.type is None and self.uses_reflect \
                and self.reflect_comptime(s, ctx):
            return
        if isinstance(s, A.ComptimeLocal) and s.params:
            if s.name in self.param_aliases or s.name in self.fns or s.name in self.structs or ctx.lookup(s.name):
                raise err(sp, f"parametric comptime alias `{s.name}` reuses a name")
            self.param_aliases[s.name] = (s.params, s.value)
            return
        if isinstance(s, A.ComptimeLocal):
            if s.type is None and isinstance(s.value, A.Subscript) and isinstance(s.value.value, A.Name) \
                    and s.value.value.id in self.generic_fns and ctx.lookup(s.value.value.id) is None \
                    and s.value.kw is None and len(self.generic_fns[s.value.value.id]) == 1:
                # `comptime times_ten = multiplier[10]`: a name for one instance of a generic function
                d = self.generic_fns[s.value.value.id][0]
                probe = A.Call(sp, s.value.value, [], [], params=list(s.value.index))
                tenv = self.infer_bindings(d, probe, ctx)
                sig = self.instantiate_fn(d, tenv, sp)
                ctx.declare(s.name, Var(sig.rust, UNIT, "fnref", mutable=False, fnref=FnRef(sig, [], sig.rust)))
                return
            if s.type is None and self._is_type_expr(s.value) and not isinstance(s.value, A.IntLit):
                # a local type alias (`comptime simd_type = SIMD[.int64, 4]`): handled as a module-level one; one
                # meaning per name in the program, since aliases are resolved by name
                te = self.type_from_expr(s.value)
                prev = self.type_aliases.get(s.name)
                if (prev is not None and prev != te) or s.name in self.structs or s.name in self.fns \
                        or ctx.lookup(s.name) is not None:
                    raise err(sp, f"local type alias `{s.name}` reuses a name")
                if not any(a.name == "_" for a in te.args):
                    self.resolve_type(te)  # (a partially bound alias is checked where it is completed)
                self.type_aliases[s.name] = te
                return
            try:
                ctx.cvals[-1][s.name] = self.const_eval(s.value)
            except TranslateError:
                if self._is_type_expr(s.value):
                    raise
                if s.type is None and self.effect_free_call(s.value, ctx):
                    # `comptime sorted = my_sort[...]()`: a call with no observable effect (no output, error, abort
                    # or mutation), so evaluating it once here gives the value Mojo computes at compile time
                    code, t = self.expr(s.value, ctx)
                    nm = rname(s.name)
                    self.line(f"let {nm}: {t.rust()} = {code};", sp)
                    ctx.declare(s.name, Var(nm, t, "loopvar" if self.is_copy_type(t) else "local", mutable=False))
                    return
                # a struct, List, String... value: substituted at each use, if pure (`expr_const`)
                key = f"{s.name}@{s.span.line}:{s.span.col}"
                self.expr_consts[key] = (s.type, s.value)
                ctx.cvals[-1][s.name] = LocalExprConst(key)
            return
        if isinstance(s, A.NestedDef):
            self.nested_def(s, ctx)
            return
        if isinstance(s, A.Match):
            self.match_stmt(s, ctx)
            return
        if isinstance(s, (A.XMatch, A.IfCase, A.WhileCase, A.PatIf)):
            for st in self.desugar_patterns(s, ctx):
                self.stmt(st, ctx)
            return
        raise err(sp, f"unsupported statement {type(s).__name__}")

    # ------------------------------------------------------------- spec twins

    def spec_type(self, t: RType) -> RType:
        if t.is_int:
            return SPECINT
        if t.kind in ("list", "array", "simd"):
            return seq_of(t.args[0])
        if t.kind == "string":
            return SSTR
        return t  # Optionals and tuples keep their exec element types; element reads are cast in specs

    def twin_of(self, sig: FnSig) -> Optional[FnSig]:
        """A spec function equal to a pure executable function, so it can be used in specifications.

        The executable function gets the extra postcondition `ret == twin(args)`, which Verus proves, so the
        twin is never trusted."""
        key = (sig.owner, sig.rust)
        if key in self.twins:
            got = self.twins[key]
            return replace(got[0], params=[replace(tp, hidden=p.hidden) for tp, p in zip(got[0].params, sig.params)]) \
                if got else None
        if key in self.twin_busy:
            # recursive use while translating: allowed only with a decreases clause
            return self._twin_sig(sig) if sig.decl.specs.decreases else None
        d = sig.decl
        ok = (sig.mode == "exec" and not sig.raises and not sig.out_param and not sig.is_init
              and not sig.fn_params and all(p.conv == "read" for p in sig.params)
              and sig.ret != UNIT and sig.ret.kind not in ("tuple", "optional") and "trusted" not in d.specs.flags
              and d.body and not self.is_wrapping(sig) and not sig.is_async
              and not any(p.kind == "region" or p.type.kind == "span" for p in sig.params)
              # a struct result with String/List fields is built or copied by functions (`m2v_copy`) that state
              # only its fields' views, not `==`, so `ret == twin(args)` would not be provable
              and not (sig.ret.kind == "struct" and sig.ret.name in self.structs
                       and not self.structs[sig.ret.name].is_copy))
        if not ok:
            self.twins[key] = None
            return None
        tsig = self._twin_sig(sig)
        self.twin_busy.add(key)
        known = set(self.instances)
        saved = (self.tenv, self.cur_struct, self.cur)
        self.tenv = dict(self.structs[sig.owner].tenv) if sig.owner else dict(sig.tenv)
        self.cur_struct = sig.owner
        self.cur = None
        try:
            ctx = Ctx(tsig, "spec", in_spec=True, spec_clause="spec")
            for p in sig.params:
                if p.name == "self":
                    ctx.declare("self", Var("self", p.type, "read"))
                else:
                    ctx.declare(p.name, Var(rname(p.name), self.spec_type(p.type), "read"))
            body = self.spec_body([st for st in d.body if not isinstance(st, A.SpecStmt)], ctx, d.span)
            dec = self.clause_codes(d.specs.decreases, ctx, "decreases") if d.specs.decreases else []
            when = self.clause_codes(d.specs.requires, ctx, "spec") if dec and d.specs.requires else []
            if dec:
                # the twin is over mathematical ints: recursion terminates on the executable domain (each
                # fixed-width argument within its type's range, as in every call of the exec function)
                for p in sig.params:
                    if p.name != "self" and p.type.is_int:
                        info = p.type.int_info
                        when.append((f"{info.min} <= {rname(p.name)} && {rname(p.name)} <= {info.max}", BOOL))
        except TranslateError:
            self.drop_opaque_instances(known)
            self.twins[key] = None
            return None
        finally:
            self.twin_busy.discard(key)
            self.tenv, self.cur_struct, self.cur = saved
        params = ", ".join(("self" if p.name == "self" else f"{rname(p.name)}: {self.spec_type(p.type).rust()}")
                           for p in sig.params)
        lines = [f"pub open spec fn {tsig.rust}({params}) -> {tsig.ret.rust()}"]
        if dec:
            # recursion terminates under the function's precondition
            lines.append("    decreases " + ", ".join(c for c, _ in dec) +
                         (" when " + " && ".join(f"({c})" for c, _ in when) if when else ""))
        lines += ["{", f"    {body}", "}"]
        self.twins[key] = (tsig, lines)
        return replace(tsig, params=[replace(tp, hidden=p.hidden) for tp, p in zip(tsig.params, sig.params)])

    def drop_opaque_instances(self, known: set[str]) -> None:
        """Forget the opaque stdlib instances requested since `known` by a twin that did not translate. They may be
        over mathematical ints, which no executable function takes. (An opaque function has no twin, so no other
        twin refers to one; an executable call that needs one requests it again.)"""
        for k in [k for k in self.instances if k not in known]:
            sig = self.instances[k]
            if "m2v_opaque" in sig.decl.other_decorators:
                del self.instances[k]
                self.pending_fns[:] = [p for p in self.pending_fns if p is not sig]

    def is_wrapping(self, sig: FnSig) -> bool:
        return sig.wrapping or "wrapping" in sig.decl.specs.flags or self.wrapping_default

    def _twin_sig(self, sig: FnSig) -> FnSig:
        params = [replace(p, type=p.type if p.name == "self" else self.spec_type(p.type)) for p in sig.params]
        return replace(sig, params=params, ret=self.spec_type(sig.ret), mode="spec", rust=f"m2v_spec_{sig.rust}",
                       fn_params={})

    # ------------------------------------------------------------- closures (lambda lifting)

    def nested_def(self, s: A.NestedDef, ctx: Ctx) -> None:
        f = self.origin_mut_params(s.func)
        if "__parameter" in f.other_decorators and f.captures is None:
            f = replace(f, captures=[("ref", "*")])  # a legacy `@__parameter` closure captures by reference
        if f.metaparams:
            # a width-generic body (`def body[width: Int](i: Int)`): instantiated where it is used (vectorize)
            v = Var(f.name, UNIT, "genfn", mutable=False)
            setattr(v, "template", f)
            ctx.declare(f.name, v)
            return
        if f.specs.invariants:
            raise err(s.span, "@invariant is for vectorize bodies and parallel task functions")
        fr = self.lift(f, f.captures or [], ctx, s.span)
        ctx.declare(f.name, Var(f.name, UNIT, "fnref", mutable=False, fnref=fr))

    def instantiate_nested(self, v: Var, e: A.Call, ctx: Ctx) -> tuple[FnRef, A.Call]:
        """A call of a generic nested def: bind its parameters from the call, then lift that instance. The lift
        happens at the call, so a by-value capture would snapshot there rather than at the definition: only
        definitions without by-value captures are instantiated."""
        f: A.FuncDef = getattr(v, "template")
        if any(c in ("var", "move") for c, _ in (f.captures or [])):
            raise err(e.span, f"a generic nested def with by-value captures (`{f.name}`)")
        pre, e = self.bind_fn_args(f, e, ctx)
        binds = self.infer_bindings(f, e, ctx, pre)
        key = "__".join(binding_key(binds[mp.name]) for mp in f.metaparams)
        cache: dict[str, FnRef] = getattr(v, "instances", None) or {}
        setattr(v, "instances", cache)
        if key not in cache:
            saved = self.tenv
            self.tenv = {**saved, **binds}
            try:
                cache[key] = self.lift(f, f.captures or [], ctx, e.span)
            finally:
                self.tenv = saved
        return cache[key], e

    def lift(self, f: A.FuncDef, captures: list[tuple[str, str]], ctx: Ctx, sp: Span) -> FnRef:
        """Lift a nested function or lambda to a top-level function; captures become leading parameters."""
        if self.cur_struct is not None:
            # `Self.P` of the enclosing struct's parameters: the lifted function has no `Self`, but it keeps the
            # parameter bindings, so the bare name means the same
            sub = lambda x: A.Name(x.span, x.attr) if isinstance(x, A.Attribute) and isinstance(x.value, A.Name) \
                and x.value.id == "Self" and x.attr in self.tenv and not isinstance(self.tenv[x.attr], RType) else None  # noqa: E731
            f = replace(f, body=A.transform(f.body, sub))
        caps: list[tuple[str, RType, A.Expr]] = []
        cap_params: list[ParamInfo] = []
        defaults = [conv for conv, name in captures if name == "*"]
        if len(defaults) > 1:
            raise err(sp, "two default capture conventions")
        captures = [(c, n) for c, n in captures if n != "*"]
        if defaults:
            # `{mut}`, `{imm}`, `{var}`, `{var^}`: every other free variable of the body, with that convention
            listed = {n for _, n in captures}
            captures += [(defaults[0], n) for n in self.free_vars(f, ctx) if n not in listed]
        outer_fns: dict[str, Var] = {}
        for n in self.used_names(f):
            v = ctx.lookup(n)
            # a sibling function without captures is the same function inside the closure (only a reference to it)
            if v is not None and ((v.conv == "fnref" and v.fnref is not None and not v.fnref.caps)
                                  or (v.conv == "genfn" and not getattr(v, "template").captures)):
                outer_fns[n] = v
        for conv, name in captures:
            v = ctx.lookup(name)
            if v is not None and v.conv == "fnref" and v.fnref is not None and conv in ("var", "ref", "read"):
                # `{var add}` of a closure `add`: its captures become this closure's hidden parameters, passed on to
                # `add`. A by-value capture is a copy of `add`; sharing its state is the same only if `add` never
                # assigns what it captured
                fr = v.fnref
                if conv == "var" and self.assigns_captures(fr):
                    raise err(sp, f"capturing the closure `{name}` by value: it assigns its own captured state")
                inner = []
                for j, (cc, ct, ccode) in enumerate(fr.caps):
                    pn = f"{name}_fcap{j}"
                    caps.append((cc, ct, ccode))
                    cap_params.append(ParamInfo(pn, cc, ct))
                    inner.append((cc, ct, A.Name(sp, pn)))
                outer_fns[name] = Var(name, UNIT, "fnref", mutable=False, fnref=FnRef(fr.sig, inner, fr.key))
                continue
            if v is None or v.conv in ("fnref", "ghost", "genfn"):
                raise err(sp, f"cannot capture `{name}`")
            if conv == "ref":
                conv = "read"
            if conv in ("var", "move"):
                # by-value capture: the closure owns a snapshot taken here (a copy, or the value itself for `x^`)
                snap = ctx.fresh(f"snap_{name}")
                t = v.type
                if conv == "move":
                    code, t = self.expr(A.Name(sp, name), ctx, consume="move")
                elif self.is_copy_type(t):
                    code, t = self.expr(A.Name(sp, name), ctx)
                else:
                    code, t = self.expr(A.Call(sp, A.Attribute(sp, A.Name(sp, name), "copy"), []), ctx)
                self.line(f"let mut {snap}: {t.rust()} = {code};", sp)
                ctx.declare(snap, Var(snap, t, "local"))
                caps.append(("mut", t, A.Name(sp, snap)))
                cap_params.append(ParamInfo(name, "mut", t))
                continue
            if conv == "mut" and v.conv in ("read", "loopvar", "result") or (conv == "mut" and not v.mutable):
                raise err(sp, f"cannot capture immutable `{name}` as `mut`")
            caps.append((conv, v.type, A.Name(sp, name)))
            cap_params.append(ParamInfo(name, conv, v.type))
        base = (f"{ctx.sig.owner}__{ctx.sig.rust}" if ctx.sig.owner else ctx.sig.rust) if ctx.sig else "closure"
        rust = rname(f"{base}__{f.name}") + f"_{ctx.fresh('c')[4:]}"
        tenv = dict(self.tenv)
        for scope in ctx.cvals:
            tenv.update({k: v for k, v in scope.items() if not isinstance(v, LocalExprConst)})
        saved = self.tenv
        self.tenv = tenv
        try:
            sig = self.signature(replace(f, captures=None))
        finally:
            self.tenv = saved
        sig.params = cap_params + sig.params
        sig.rust = rust
        for mp in f.metaparams:
            if mp.name in sig.fn_params:
                tenv[mp.name] = sig.fn_params[mp.name]  # a bound function, with its captures as hidden parameters
        sig.tenv = tenv
        sig.owner = None
        sig.wrapping = ctx.wrapping
        sig.outer_fns = outer_fns
        if rust in self.lifted:
            # the same lambda lifted again under the same name (a type peek evaluated it, then restored the fresh
            # name counter): one definition. A different function under the same name would be a translator bug.
            old_sig = self.lifted[rust]
            if old_sig.decl.span != sig.decl.span or {k: binding_key(v) for k, v in old_sig.tenv.items()
                                                      if isinstance(v, (RType, int, bool, StrConst, FloatConst))} \
                    != {k: binding_key(v) for k, v in sig.tenv.items()
                        if isinstance(v, (RType, int, bool, StrConst, FloatConst))}:
                raise err(sp, f"two different closures named `{rust}` (translator limitation)")
            return FnRef(old_sig, caps, rust)
        self.lifted[rust] = sig
        self.pending_fns.append(sig)
        return FnRef(sig, caps, rust)

    @staticmethod
    def used_names(f: A.FuncDef) -> list[str]:
        out: list[str] = []

        def walk(x: object) -> None:
            if isinstance(x, A.Name):
                if x.id not in out:
                    out.append(x.id)
            elif isinstance(x, (list, tuple)):
                for y in x:
                    walk(y)
            elif hasattr(x, "__dataclass_fields__") and not isinstance(x, (Span, A.TypeRef)):
                for fld in x.__dataclass_fields__:
                    walk(getattr(x, fld))
        walk(f.body)
        return out

    @staticmethod
    def assigns_captures(fr: FnRef) -> bool:
        """Whether the lifted closure's body may change a captured variable: an assignment to it, or a use as a
        call argument (which could be a `mut` argument)."""
        names = {p.name for p in fr.sig.params[:len(fr.caps)]}
        found = [False]

        def root(x: A.Expr) -> Optional[str]:
            while isinstance(x, (A.Attribute, A.Subscript)):
                x = x.value
            return x.id if isinstance(x, A.Name) else None

        def walk(x: object) -> None:
            if isinstance(x, (A.Assign, A.AugAssign)) and root(x.target) in names:
                found[0] = True
            if isinstance(x, A.NamedExpr) and (x.target in names or (x.place is not None and root(x.place) in names)):
                found[0] = True
            if isinstance(x, A.Call) and (any(root(a) in names for a in x.args if isinstance(a, (A.Name, A.Attribute)))
                                          or (isinstance(x.func, A.Attribute) and root(x.func.value) in names)):
                found[0] = True  # an argument (maybe `mut`), or a method's receiver (maybe `mut self`)
            if isinstance(x, (list, tuple)):
                for y in x:
                    walk(y)
            elif hasattr(x, "__dataclass_fields__") and not isinstance(x, (Span, A.TypeRef)):
                for fld in x.__dataclass_fields__:
                    walk(getattr(x, fld))
        walk(fr.sig.decl.body)
        return found[0]

    def free_vars(self, f: A.FuncDef, ctx: Ctx) -> list[str]:
        """The outer local variables a nested function's body uses: names it reads or assigns that it does not
        declare itself (parameters, `var`, loop and pattern targets, ...) and that are variables here."""
        declared = {p.name for p in f.params}
        used: list[str] = []

        def walk(x: object) -> None:
            if isinstance(x, A.Name):
                if x.id not in used:
                    used.append(x.id)
                return
            if isinstance(x, (A.VarDecl, A.ComptimeLocal)):
                declared.add(x.name)
            elif isinstance(x, A.VarDeclTuple):
                declared.update(x.names)
            elif isinstance(x, (A.For, A.ComptimeFor)):
                declared.add(x.target)
                declared.update(getattr(x, "targets", []))
            elif isinstance(x, A.ListComp):
                declared.add(x.var)
            elif isinstance(x, A.With) and x.target:
                declared.add(x.target)
            elif isinstance(x, A.Try) and x.handler_name:
                declared.add(x.handler_name)
            elif isinstance(x, A.Pattern):
                declared.add(x.name)
                declared.update(x.binders)
            elif isinstance(x, A.Lambda):
                declared.update(n for n, _ in x.params)
            elif isinstance(x, A.NestedDef):
                declared.add(x.func.name)
            if isinstance(x, (list, tuple)):
                for y in x:
                    walk(y)
            elif hasattr(x, "__dataclass_fields__") and not isinstance(x, (Span, A.TypeRef)):
                for fld in x.__dataclass_fields__:
                    walk(getattr(x, fld))

        walk(f.body)
        out = []
        for n in used:
            v = ctx.lookup(n)
            if n not in declared and v is not None and v.conv not in ("fnref", "ghost", "genfn"):
                out.append(n)
        return out

    def lambda_ref(self, lam: A.Lambda, ctx: Ctx) -> FnRef:
        if not lam.typed:
            raise err(lam.span, "untyped lambdas are only for forall()/exists()")
        convs = lam.convs or ["read"] * len(lam.params)
        kinds = lam.kinds or ["normal"] * len(lam.params)
        params = [A.Param(n, c, t, None, lam.span, k) for (n, t), c, k in zip(lam.params, convs, kinds)]
        if lam.captures is not None:
            captures = lam.captures
        else:
            # Mojo lambdas capture their free variables immutably.
            names = [n for n, _ in lam.params]
            captures = [("read", n) for n in self.free_names(lam.body, set(names), ctx)]
        specs = A.FuncSpecs()
        f = A.FuncDef("lambda", params, lam.ret, lam.raises, None, [A.Return(lam.span, lam.body)], specs, [], lam.span)
        fr = self.lift(f, captures, ctx, lam.span)
        # A lambda requires exactly that evaluating its expression is safe (its weakest precondition).
        tctx = Ctx(fr.sig, "exec", wrapping=ctx.wrapping)
        for fname, fv in fr.sig.outer_fns.items():
            tctx.declare(fname, fv)
        for p in fr.sig.params:
            tctx.declare(p.name, Var(rname(p.name), p.type, p.conv))
        fr.sig.decl.specs.requires.extend(self.wp(lam.body, tctx))
        return fr

    def wp(self, e: A.Expr, ctx: Ctx) -> list[A.Expr]:
        """Safety obligations of evaluating a pure expression: no overflow, no division by zero, shifts in range."""
        out: list[A.Expr] = []
        sp = e.span

        def typ(x: A.Expr) -> RType:
            saved_pre, saved_tmp, saved_pend = list(ctx.pre), ctx.tmp, dict(ctx.pending)
            try:
                return self.expr(x, ctx)[1]
            finally:
                ctx.pre, ctx.tmp, ctx.pending = saved_pre, saved_tmp, saved_pend

        def bound(x: A.Expr, t: RType) -> A.Expr:
            n = t.name
            return A.Compare(sp, A.Attribute(sp, A.Name(sp, n), "MIN"), ["<=", "<="], [x, A.Attribute(sp, A.Name(sp, n), "MAX")])

        def walk(x: A.Expr, guard: Optional[A.Expr]) -> None:
            obligations: list[A.Expr] = []
            if isinstance(x, A.BinOp):
                walk(x.left, guard)
                walk(x.right, guard)
                t = typ(x)
                if t.is_int and ctx.wrapping and (x.op in BIN_ARITH or x.op in ("//", "%")):
                    # wraps / gives 0, as in Mojo; but a signed MIN // -1 stays an obligation (as in the prelude)
                    if x.op in ("//", "%") and t.int_info.signed:
                        obligations.append(A.UnaryOp(sp, "not", A.BoolOp(sp, "and", [
                            A.Compare(sp, x.left, ["=="], [A.Attribute(sp, A.Name(sp, t.name), "MIN")]),
                            A.Compare(sp, x.right, ["=="], [A.UnaryOp(sp, "-", A.IntLit(sp, 1))])])))
                elif t.is_int:
                    if x.op in BIN_ARITH:
                        obligations.append(bound(x, t))
                    elif x.op in PRELUDE_DIV:
                        obligations.append(A.Compare(sp, x.right, ["!="], [A.IntLit(sp, 0)]))
                        if t.int_info.signed:
                            obligations.append(A.UnaryOp(sp, "not", A.BoolOp(sp, "and", [
                                A.Compare(sp, x.left, ["=="], [A.Attribute(sp, A.Name(sp, t.name), "MIN")]),
                                A.Compare(sp, x.right, ["=="], [A.IntLit(sp, -1)])])))
                    elif x.op in ("<<", ">>"):
                        obligations.append(A.Compare(sp, A.IntLit(sp, 0), ["<=", "<"], [x.right, A.IntLit(sp, t.int_info.bits)]))
            elif isinstance(x, A.UnaryOp):
                walk(x.operand, guard)
                t = typ(x)
                if x.op == "-" and t.is_int and not ctx.wrapping:
                    obligations.append(bound(x, t))
            elif isinstance(x, A.IfExp):
                walk(x.test, guard)
                walk(x.body, x.test if guard is None else A.BoolOp(sp, "and", [guard, x.test]))
                neg = A.UnaryOp(sp, "not", x.test)
                walk(x.orelse, neg if guard is None else A.BoolOp(sp, "and", [guard, neg]))
            elif isinstance(x, A.BoolOp):
                acc: Optional[A.Expr] = guard
                for v in x.values:
                    walk(v, acc)
                    nxt = v if x.op == "and" else A.UnaryOp(sp, "not", v)
                    acc = nxt if acc is None else A.BoolOp(sp, "and", [acc, nxt])
            elif isinstance(x, A.Compare):
                walk(x.left, guard)
                for c in x.comparators:
                    walk(c, guard)
            elif isinstance(x, (A.Call, A.Subscript, A.Attribute, A.TupleLit, A.ListLit)):
                for val in vars(x).values():
                    if isinstance(val, A.Expr):
                        walk(val, guard)
                    elif isinstance(val, list):
                        for i in val:
                            if isinstance(i, A.Expr):
                                walk(i, guard)
            for ob in obligations:
                out.append(ob if guard is None else A.Call(sp, A.Name(sp, "implies"), [guard, ob]))
        walk(e, None)
        return out

    def free_names(self, e: object, bound: set[str], ctx: Ctx) -> list[str]:
        out: list[str] = []

        def walk(x: object) -> None:
            if isinstance(x, A.Name):
                v = ctx.lookup(x.id)
                if x.id not in bound and v is not None and v.conv not in ("fnref",) and x.id not in out:
                    out.append(x.id)
            elif isinstance(x, A.Lambda):
                raise err(x.span, "nested lambdas")
            elif isinstance(x, (A.Expr, A.Stmt)):
                for val in vars(x).values():
                    if isinstance(val, list):
                        for i in val:
                            walk(i)
                    elif isinstance(val, tuple):
                        for i in val:
                            walk(i)
                    else:
                        walk(val)
        walk(e)
        return out

    # ---- general patterns (XMatch / if case / while case): conditions and bindings over existing constructs

    @staticmethod
    def _is_place(e: A.Expr) -> bool:
        return isinstance(e, A.Name) or (isinstance(e, (A.Attribute, A.Subscript)) and StatementsMixin._is_place(e.value)
                                         and (not isinstance(e, A.Subscript) or all(
                                             isinstance(i, (A.IntLit, A.Name)) for i in e.index)))

    def pat_compile(self, p: A.XPat, subj: A.Expr, st: RType, ctx: Ctx, sp: Span
                    ) -> tuple[list[A.Expr], list[tuple[str, str, A.Expr, RType]]]:
        """The conditions (checked in order, short-circuit) under which `subj` (of type `st`) matches `p`, and the
        names `p` binds (name, convention, expression, type)."""
        if p.kind == "wild":
            return [], []
        if p.kind == "bind":
            return [], [(p.name, p.conv, subj, st)]
        if p.kind == "value" or p.kind == "eq":
            assert p.expr is not None
            return [A.Compare(sp, subj, ["=="], [p.expr])], []
        if p.kind == "as":
            c, b = self.pat_compile(p.subs[0], subj, st, ctx, sp)
            return c, b + [(p.name, "", subj, st)]
        if p.kind == "or":
            alts = []
            for q in p.subs:
                c, b = self.pat_compile(q, subj, st, ctx, sp)
                if b:
                    raise err(sp, "an `|` pattern that binds names")
                alts.append(A.BoolOp(sp, "and", c) if len(c) > 1 else (c[0] if c else A.BoolLit(sp, True)))
            return [A.BoolOp(sp, "or", alts)], []
        if p.kind == "member":
            if st.kind == "optional" and p.name == "None":
                return [A.UnaryOp(sp, "not", subj)], []
            return [A.Compare(sp, subj, ["=="], [A.ImplicitMember(sp, p.name)])], []
        if p.kind == "case":
            if st.kind != "optional" or p.name != "Some" or len(p.subs) != 1:
                raise err(sp, f"`.{p.name}(...)` pattern on {st} (`.Some(p)` on an Optional is modeled)")
            c, b = self.pat_compile(p.subs[0], A.Call(sp, A.Attribute(sp, subj, "value"), []), st.args[0], ctx, sp)
            return [subj] + c, b
        if p.kind == "brace":
            # `{a, b}`: a value pattern, the subject compared (`==`) with `{a, b}` built as the subject's type
            if st.kind != "struct" or st.name not in self.structs or self.structs[st.name].decl.metaparams:
                raise err(sp, f"`{{...}}` pattern on {st}")
            items = [q.expr for q in p.subs]
            if any(q.kind != "value" or x is None for q, x in zip(p.subs, items)):
                raise err(sp, "`{...}` pattern of literals")
            ctor = A.Call(sp, A.Name(sp, self.structs[st.name].decl.name), items)  # type: ignore[arg-type]
            return [A.Compare(sp, subj, ["=="], [ctor])], []
        if p.kind == "struct":
            if st.kind != "struct" or st.name not in self.structs:
                raise err(sp, f"struct pattern on {st}")
            fields = dict(self.structs[st.name].fields)
            order = [f for f, _ in self.structs[st.name].fields]
            pairs = list(zip(order, p.subs)) + list(p.fields)
            if len(p.subs) > len(order) or any(f not in fields for f, _ in pairs):
                raise err(sp, f"pattern fields of {st.name}")
            cs, bs = [], []
            for f, q in pairs:
                c, b = self.pat_compile(q, A.Attribute(sp, subj, f), fields[f], ctx, sp)
                cs += c
                bs += b
            return cs, bs
        if p.kind == "tuple":
            if st.kind != "tuple" or len(st.args) != len(p.subs):
                raise err(sp, f"tuple pattern of {len(p.subs)} on {st}")
            cs, bs = [], []
            for k, q in enumerate(p.subs):
                c, b = self.pat_compile(q, A.Subscript(sp, subj, [A.IntLit(sp, k)]), st.args[k], ctx, sp)
                cs += c
                bs += b
            return cs, bs
        if p.kind == "list":
            if st.kind != "list":
                raise err(sp, f"list pattern on {st}")
            n = len(p.subs)
            ln = A.Call(sp, A.Name(sp, "len"), [subj])
            cs = [A.Compare(sp, ln, ["=="], [A.IntLit(sp, n)])] if p.star < 0 else \
                [A.Compare(sp, ln, [">="], [A.IntLit(sp, n - 1)])]
            bs = []
            for k, q in enumerate(p.subs):
                if k == p.star:
                    after = n - 1 - k
                    end = A.BinOp(sp, "-", ln, A.IntLit(sp, after))
                    bs.append((p.name, "var", A.Subscript(sp, subj, [A.Slice(sp, A.IntLit(sp, k), end, None, True)]), st))
                    continue
                idx: A.Expr = A.IntLit(sp, k) if p.star < 0 or k < p.star else A.BinOp(sp, "-", ln, A.IntLit(sp, n - k))
                c, b = self.pat_compile(q, A.Subscript(sp, subj, [idx]), st.args[0], ctx, sp)
                cs += c
                bs += b
            return cs, bs
        raise err(sp, f"pattern `{p.kind}`")

    def pat_branch(self, p: A.XPat, subj: A.Expr, guard: Optional[A.Expr], body: list[A.Stmt], ctx: Ctx, sp: Span
                   ) -> tuple[A.Expr, list[A.Stmt]]:
        """The test and the body (bindings first) of one pattern branch."""
        st = self.peek_type(subj, ctx)
        if st is None:
            raise err(sp, "match subject of unknown type")
        conds, binds = self.pat_compile(p, subj, st, ctx, sp)
        if len({b[0] for b in binds}) != len(binds):
            raise err(sp, "a pattern binding a name twice")
        if guard is not None:
            g = A.subst_names(guard, {name: e for name, _, e, _ in binds})
            if g is None:
                raise err(sp, "a guard that rebinds a pattern name")
            conds = conds + [g]
        test = A.BoolOp(sp, "and", conds) if len(conds) > 1 else (conds[0] if conds else A.BoolLit(sp, True))
        pre: list[A.Stmt] = []
        for name, conv, e, t in binds:
            if conv == "ref" or (conv == "" and not self.is_copy_type(t) and self._is_place(e)):
                if not self._is_place(e):
                    raise err(sp, f"`ref {name}` of a value that is not a place")
                pre.append(A.VarDecl(sp, name, None, e, is_ref=True))
            else:
                v = e if self.is_copy_type(t) or (isinstance(e, A.Subscript) and any(
                    isinstance(i, A.Slice) for i in e.index)) else A.Call(sp, A.Attribute(sp, e, "copy"), [])
                pre.append(A.VarDecl(sp, name, None, v))
        return test, pre + list(body)

    def desugar_patterns(self, s: A.Stmt, ctx: Ctx) -> list[A.Stmt]:
        """`match` with general patterns, `if case`, `while case` as `if` / `while` over existing constructs
        (through `PatIf`, which binds each subject once, when it is reached)."""
        sp = s.span
        if isinstance(s, A.XMatch):
            out: list[A.Stmt] = []
            subj = s.subject
            if not (self._is_place(subj) and not isinstance(subj, A.Subscript)):
                tmp = f"m2v_ms_{sp.line}_{sp.col}"
                out.append(A.VarDecl(sp, tmp, None, subj))
                subj = A.Name(sp, tmp)
            node: list[A.Stmt] = []
            for p, guard, body in reversed(s.cases):
                node = [A.PatIf(sp, p, subj, guard, body, node)]
            return out + node
        if isinstance(s, A.IfCase):
            node = list(s.orelse)
            for pat, e, body in reversed(s.branches):
                node = [A.If(sp, e, body, node)] if pat is None else [A.PatIf(sp, pat, e, None, body, node)]
            return node
        if isinstance(s, A.WhileCase):
            if self._loop_exits(s.orelse):
                raise err(sp, "`break`/`continue` in the `else` of a `while case` (they would leave the outer loop)")
            return [A.While(sp, A.BoolLit(sp, True),
                            [A.PatIf(sp, s.pat, s.subject, None, s.body, list(s.orelse) + [A.Break(sp)])], [], s.specs)]
        if isinstance(s, A.PatIf):
            pre: list[A.Stmt] = []
            subj = s.subject
            if not (self._is_place(subj) and not isinstance(subj, A.Subscript)):
                tmp = f"m2v_ps_{sp.line}_{sp.col}_{ctx.fresh('k')}"
                self.stmt(A.VarDecl(sp, tmp, None, subj), ctx)
                subj = A.Name(sp, tmp)
            test, body = self.pat_branch(s.pat, subj, s.guard, s.body, ctx, sp)
            return [A.If(sp, test, body, s.orelse)]
        raise err(sp, "pattern statement")

    @staticmethod
    def _loop_exits(stmts: list) -> bool:
        """`break` or `continue` among the statements, outside nested loops."""
        def visit(x: object) -> bool:
            if isinstance(x, (A.Break, A.Continue)):
                return True
            if isinstance(x, (A.While, A.For, A.WhileCase)):
                return False
            if isinstance(x, list):
                return any(visit(y) for y in x)
            if isinstance(x, A.Stmt) and hasattr(x, "__dataclass_fields__"):
                return any(visit(getattr(x, k)) for k in x.__dataclass_fields__)
            return False
        return visit(stmts)

    REFLECT_DTYPES = {"Int": "int", "UInt": "uint", "Int8": "int8", "Int16": "int16", "Int32": "int32",
                   "Int64": "int64", "Int128": "int128", "Int256": "int256", "UInt8": "uint8", "UInt16": "uint16",
                   "UInt32": "uint32", "UInt64": "uint64", "UInt128": "uint128", "UInt256": "uint256"}

    def reflect_of(self, e: A.Expr) -> Optional["StructInfo"]:
        """The struct `reflect[T]` reflects (`e` is that subscript), or None if `e` is not one."""
        if not (isinstance(e, A.Subscript) and isinstance(e.value, A.Name) and e.value.id == "reflect"
                and len(e.index) == 1 and e.kw is None and "reflect" not in self.fns
                and (self.cur is None or self.cur.lookup("reflect") is None)):
            return None
        rt = self.resolve_type(self.type_from_expr(e.index[0]))
        if rt.kind != "struct" or rt.name not in self.structs or "m2v_opaque" in self.structs[rt.name].decl.decorators:
            raise err(e.span, f"reflect[{rt}]: field reflection of a struct defined in the program")
        return self.structs[rt.name]

    def reflect_index(self, k: A.Expr, n: int, sp: Span) -> Optional[int]:
        try:
            i = self.const_eval(k.value if isinstance(k, A.KwArg) else k)
        except TranslateError:
            return None  # (inside a `comptime for`, known once the loop is unrolled)
        if isinstance(i, bool) or not 0 <= i < n:
            raise err(sp, f"field index {i} out of range (the struct has {n} fields)")
        return i

    def reflect_rewrite(self, e: A.Expr) -> Optional[A.Expr]:
        """Field reflection with a known struct and index, as plain code: `reflect[T].field_count()` is the count,
        `.field_names()` a list of the names, `.field_ref[k](x)` the place `x.<field k>`, `.field_offset[index=k]()`
        the field's offset in the C layout (`layout`)."""
        sp = e.span
        if not isinstance(e, A.Call) or e.kwargs:
            return None
        f = e.func
        if isinstance(f, A.Attribute) and f.attr in ("field_count", "field_names") and not e.args and not e.params:
            info = self.reflect_of(f.value)
            if info is None:
                return None
            if f.attr == "field_count":
                return A.IntLit(sp, len(info.fields))
            return A.ListLit(sp, [A.StrLit(sp, n) for n, _ in info.fields])
        ref_att, ref_idx = (f.value, list(f.index)) if isinstance(f, A.Subscript) and not e.params else (f, list(e.params))
        if isinstance(ref_att, A.Attribute) and ref_att.attr == "field_ref" and len(ref_idx) == 1 and len(e.args) == 1:
            info = self.reflect_of(ref_att.value)  # `reflect[T].field_ref[k](x)` (parsed with `[k]` as parameters)
            if info is None:
                return None
            i = self.reflect_index(ref_idx[0], len(info.fields), sp)
            return None if i is None else A.Attribute(sp, e.args[0], info.fields[i][0])
        if isinstance(f, (A.Subscript, A.Attribute)) and not e.args:
            att = f.value if isinstance(f, A.Subscript) else f
            idx = list(f.index) if isinstance(f, A.Subscript) else list(e.params)
            if isinstance(att, A.Attribute) and att.attr == "field_offset" and len(idx) == 1:
                info = self.reflect_of(att.value)
                if info is None:
                    return None
                if isinstance(idx[0], A.KwArg) and idx[0].name == "name" and isinstance(idx[0].value, A.StrLit):
                    names_ = [n for n, _ in info.fields]
                    if idx[0].value.value not in names_:
                        raise err(sp, f"`{info.name}` has no field `{idx[0].value.value}`")
                    i = names_.index(idx[0].value.value)  # `field_offset[name="id"]()`
                else:
                    i = self.reflect_index(idx[0], len(info.fields), sp)
                if i is None:
                    return None
                off = 0
                for k, (_, ft) in enumerate(info.fields):
                    fs, fa = self.layout(ft, sp)
                    off = (off + fa - 1) // fa * fa
                    if k == i:
                        return A.IntLit(sp, off)
                    off += fs
        return None

    def reflect_type(self, e: A.Expr, ctx: Optional["Ctx"]) -> Optional[RType]:
        """The type a reflection expression denotes: `types[k]` of `comptime types = reflect[T].field_types()`,
        `reflect[T].field_types()[k]`, or `h.T` of `comptime h = reflect[T].field["name"]`."""
        cv = (lambda n: ctx.cval(n)) if ctx is not None else (lambda n: None)
        if isinstance(e, A.Subscript) and len(e.index) == 1 and e.kw is None:
            ts: Optional[tuple] = None
            if isinstance(e.value, A.Name) and isinstance(cv(e.value.id), ReflectTypes):
                ts = cv(e.value.id).types  # type: ignore[union-attr]
            elif isinstance(e.value, A.Call) and isinstance(e.value.func, A.Attribute) \
                    and e.value.func.attr == "field_types" and not e.value.args:
                info = self.reflect_of(e.value.func.value)
                ts = tuple(t for _, t in info.fields) if info is not None else None
            if ts is not None:
                i = self.reflect_index(e.index[0], len(ts), e.span)
                if i is None:
                    raise err(e.span, "a field type index that is not known at compile time")
                return ts[i]
        if isinstance(e, A.Attribute) and e.attr == "T" and isinstance(e.value, A.Name) \
                and isinstance(cv(e.value.id), ReflectHandle):
            return cv(e.value.id).type  # type: ignore[union-attr]
        return None

    def reflect_comptime(self, s: A.ComptimeLocal, ctx: "Ctx") -> bool:
        """`comptime` locals that hold reflection results (field names, field types, field handles, a field's
        type)."""
        v = s.value
        if isinstance(v, A.Call) and isinstance(v.func, A.Attribute) and v.func.attr == "name" and not v.args \
                and not v.kwargs and isinstance(v.func.value, A.Subscript) and isinstance(v.func.value.value, A.Name) \
                and v.func.value.value.id == "reflect" and len(v.func.value.index) == 1 and "reflect" not in self.fns:
            rt = self.resolve_type(self.type_from_expr(v.func.value.index[0]))
            # `comptime type_name = reflect[T].name()`: a compile-time string, bound like a String parameter
            self.tenv = {**self.tenv, s.name: StrConst(self.reflect_name(rt, s.span))}
            return True
        if isinstance(v, A.ListLit) and v.elts and all(isinstance(x, A.StrLit) for x in v.elts):
            key = f"{s.name}@{s.span.line}:{s.span.col}"  # `reflect[T].field_names()`, rewritten to its list
            self.expr_consts[key] = (None, v)
            ctx.cvals[-1][s.name] = LocalExprConst(key)
            return True
        if isinstance(v, A.Call) and isinstance(v.func, A.Attribute) and v.func.attr == "field_types" and not v.args:
            info = self.reflect_of(v.func.value)
            if info is not None:
                ctx.cvals[-1][s.name] = ReflectTypes(tuple(t for _, t in info.fields))
                return True
        if isinstance(v, A.Subscript) and isinstance(v.value, A.Attribute) and v.value.attr == "field" \
                and len(v.index) == 1 and isinstance(v.index[0], A.StrLit):
            info = self.reflect_of(v.value.value)
            if info is not None:
                ft = dict(info.fields).get(v.index[0].value)
                if ft is None:
                    raise err(s.span, f"`{info.name}` has no field `{v.index[0].value}`")
                ctx.cvals[-1][s.name] = ReflectHandle(ft)
                return True
        t = self.reflect_type(v, ctx)
        if t is not None:
            # a type, bound like a type parameter for the rest of the function (rebound by each unrolled iteration)
            self.tenv = {**self.tenv, s.name: t}
            ctx.cvals[-1][s.name] = t
            return True
        return False

    def reflect_name(self, t: RType, sp: Span) -> str:
        """Mojo 1.2's `reflect[T].name()` for the types whose spelling is known (probed, docs/semantics-facts.md):
        scalars are `SIMD[DType.x, 1]`, user structs are qualified by the module (the file's stem), List is not,
        Optional is `std.collections.optional.Optional[...]`; value parameters print as `5 : SIMD[DType.int, 1]`.
        Dict, Tuple, ... print stdlib-internal parameters, so they are rejected."""
        if t.is_int:
            return f"SIMD[DType.{self.REFLECT_DTYPES[t.name]}, 1]"
        if t == BOOL:
            return "Bool"
        if t.kind == "float":
            return f"SIMD[DType.{t.name.lower()}, 1]"
        if t.kind == "string":
            return "String"
        if t.kind == "simd":
            inner = self.reflect_name(t.args[0], sp)
            return inner.replace(", 1]", f", {t.name}]")
        if t.kind == "list":
            return f"List[{self.reflect_name(t.args[0], sp)}]"
        if t.kind == "optional":
            return f"std.collections.optional.Optional[{self.reflect_name(t.args[0], sp)}]"
        if t.kind == "struct" and t.name in self.structs and "m2v_opaque" not in self.structs[t.name].decl.decorators:
            info = self.structs[t.name]
            stem = os.path.splitext(os.path.basename(sp.file))[0]
            if not stem.isidentifier():
                raise err(sp, f"reflect[...].name() in a module whose name `{stem}` is not an identifier")
            d = info.decl
            if d.metaparams:
                args = []
                for mp in d.metaparams:
                    b = info.tenv.get(mp.name)
                    if isinstance(b, bool):
                        args.append("True" if b else "False")
                        continue
                    if isinstance(b, int) and (mp.kind.name == "Int" or mp.kind.name in INT_TYPES) and not mp.kind.args:
                        # a value parameter: `5 : SIMD[DType.int, 1]` (observed)
                        args.append(f"{b} : {self.reflect_name(int_type(mp.kind.name) if mp.kind.name != 'Int' else INT, sp)}")
                        continue
                    if not isinstance(b, RType):
                        raise err(sp, f"reflect[{t}].name() with a value parameter")
                    args.append(self.reflect_name(b, sp))
                return f"{stem}.{d.name}[{', '.join(args)}]"
            return f"{stem}.{d.name}"
        raise err(sp, f"reflect[{t}].name() (Mojo's spelling of this type is not modeled)")

    def expand_param_alias(self, name: str, args: list[A.Expr], sp: Span) -> A.Expr:
        """`AddOne[8]` / `Sq[3]`: the alias's value with its parameters replaced by the arguments (positional or
        keyword; defaults fill the rest)."""
        mps, value = self.param_aliases[name]
        pos = [a for a in args if not isinstance(a, A.KwArg)]
        kws = {a.name: a.value for a in args if isinstance(a, A.KwArg)}
        if len(pos) > len(mps) or set(kws) - {m.name for m in mps}:
            raise err(sp, f"`{name}` takes {len(mps)} parameters")
        mapping: dict[str, A.Expr] = {}
        for i, mp in enumerate(mps):
            a = pos[i] if i < len(pos) else kws.get(mp.name, mp.default)
            if a is None:
                raise err(sp, f"`{name}` needs its parameter `{mp.name}`")
            mapping[mp.name] = a
        out = A.subst_names(value, mapping)
        if out is None:
            raise err(sp, f"cannot expand `{name}[...]`")
        return out

    def format_call(self, fmt: A.StrLit, e: A.Call, ctx: Ctx) -> tuple[str, RType]:
        """`"{0} {1} {0}".format(a, b)` / `"{} {}".format(a, b)`: the pieces and the arguments' written text, as
        `String(...)`. `{{` / `}}` are braces; named fields and format specs are not modeled. Each argument is
        evaluated once, in order, before formatting (as Mojo)."""
        sp, t = e.span, fmt.value
        pieces: list[Union[str, int]] = []
        buf, i, auto, manual = "", 0, 0, False
        while i < len(t):
            c = t[i]
            if t.startswith("{{", i) or t.startswith("}}", i):
                buf += c
                i += 2
                continue
            if c == "{":
                j = t.find("}", i)
                field_ = t[i + 1:j] if j >= 0 else None
                if field_ is None or not (field_ == "" or field_.isdigit()):
                    raise err(sp, "String.format with a named field or a format spec")
                if field_ == "":
                    idx, auto = auto, auto + 1
                else:
                    idx, manual = int(field_), True
                if pieces and isinstance(pieces[-1], str) or buf:
                    pass
                if buf:
                    pieces.append(buf)
                    buf = ""
                pieces.append(idx)
                i = j + 1
                continue
            if c == "}":
                raise err(sp, "String.format: a single `}`")
            buf += c
            i += 1
        if buf:
            pieces.append(buf)
        if auto and manual:
            raise err(sp, "String.format mixing automatic and numbered fields")
        if any(isinstance(x, int) and x >= len(e.args) for x in pieces):
            raise err(sp, "String.format: a field without an argument")
        args = self.hoist_operands(list(e.args), ctx, sp)
        parts: list[A.Expr] = [A.StrLit(sp, x) if isinstance(x, str) else args[x] for x in pieces]
        if not parts:
            return self.str_lit("", ctx)
        return self.expr(A.Call(sp, A.Name(sp, "String"), parts), ctx)

    def effect_free_call(self, e: A.Expr, ctx: Ctx) -> bool:
        """A call of a user function whose body (and every user function it calls, transitively) has no output,
        `raise`, `abort`, mutable or owned arguments, pointers or allocation: its value is all it does."""
        if isinstance(e, A.Call) and isinstance(e.func, A.Lambda) and e.func.captures in (None, []) and not e.kwargs:
            # `(lambda (x: Int) {} -> Int: x * 2)(21)`: pure when its body only calls pure functions
            calls: list[A.Expr] = []
            A.transform([e.func.body] + list(e.args), lambda x: calls.append(x) if isinstance(x, A.Call) else None)
            return all(self.effect_free_call(c, ctx) for c in calls)
        if not (isinstance(e, A.Call) and isinstance(e.func, A.Name)):
            return False
        seen: set[str] = set()

        def fn_ok(name: str) -> bool:
            if name in seen:
                return True
            seen.add(name)
            ds = [g.decl for g in self.fns.get(name, [])] + list(self.generic_fns.get(name, []))
            if not ds:
                return False
            for d in ds:
                if d.raises or any(p.convention in ("mut", "var", "out", "ref", "deinit") for p in d.params):
                    return False
                if not body_ok(d.body):
                    return False
            return True

        def expr_ok(x: object) -> bool:
            if isinstance(x, A.Call) and isinstance(x.func, A.Name):
                n = x.func.id
                if n in ("print", "abort", "alloc", "dealloc", "external_call") or n.startswith("__mlir"):
                    return False
                if (n in self.fns or n in self.generic_fns) and ctx.lookup(n) is None and not fn_ok(n):
                    return False
            if isinstance(x, (A.Raise, A.Await)):
                return False
            if isinstance(x, list):
                return all(expr_ok(y) for y in x)
            if hasattr(x, "__dataclass_fields__"):
                return all(expr_ok(getattr(x, k)) for k in x.__dataclass_fields__)
            return True

        def body_ok(b: list) -> bool:
            return expr_ok(b)

        return expr_ok(e) and fn_ok(e.func.id) if (e.func.id in self.fns or e.func.id in self.generic_fns) else False

    def taken_branch_returns(self, s: A.ComptimeIf) -> bool:
        """The branch a `comptime if` takes ends with `return` or `raise` (so what follows never runs)."""
        try:
            branch = s.body if self.comptime_bool(s.test) else s.orelse
        except TranslateError:
            return False
        if len(branch) == 1 and isinstance(branch[0], A.ComptimeIf):
            return self.taken_branch_returns(branch[0])
        return bool(branch) and isinstance(branch[-1], (A.Return, A.Raise))

    def comptime_case(self, s: A.ComptimeMatch) -> list[A.Stmt]:
        """The body of the first case of a `comptime match` that matches (none: no statements, as Mojo)."""
        subj_is_type = self._is_type_expr(s.subject)
        if not subj_is_type and any(pat.kind in ("tuple", "bind") or guard is not None for pat, guard, _ in s.cases):
            return self.comptime_case_values(s)
        for pat, guard, body in s.cases:
            if guard is not None:
                raise err(s.span, "a guard in a `comptime match`")
            if pat.kind == "wild":
                return body
            if pat.kind not in ("eq", "value") or pat.expr is None:
                raise err(s.span, "`comptime match` cases are `case == X:` and `case _:`")
            if subj_is_type or self._is_type_expr(pat.expr):
                a = self.resolve_type(self.type_from_expr(s.subject))
                b = self.resolve_type(self.type_from_expr(pat.expr))
                hit = a == b
            else:
                hit = self.const_eval(s.subject) == self.const_eval(pat.expr)
            if hit:
                return body
        return []

    def comptime_case_values(self, s: A.ComptimeMatch) -> list[A.Stmt]:
        """`comptime match (m, n):` over compile-time values, with literal, binding, tuple and wildcard patterns and
        guards: the first case that matches; its bindings are comptime values in its body."""
        def value(e: A.Expr):
            if isinstance(e, A.TupleLit):
                return tuple(value(x) for x in e.elts)
            return self.const_eval(e)

        def match(p: A.XPat, v) -> Optional[dict]:
            if p.kind == "wild":
                return {}
            if p.kind == "bind" and not p.conv:
                return {p.name: v}
            if p.kind in ("value", "eq") and p.expr is not None:
                return {} if not isinstance(v, tuple) and self.const_eval(p.expr) == v else None
            if p.kind == "tuple" and isinstance(v, tuple) and len(v) == len(p.subs):
                out: dict = {}
                for sp_, sv in zip(p.subs, v):
                    m = match(sp_, sv)
                    if m is None:
                        return None
                    out.update(m)
                return out
            if p.kind == "tuple":
                return None
            raise err(s.span, f"a `{p.kind}` pattern in a `comptime match`")
        subj = value(s.subject)
        for pat, guard, body in s.cases:
            binds = match(pat, subj)
            if binds is None:
                continue
            if guard is not None:
                saved = self.tenv
                self.tenv = {**saved, **binds}
                try:
                    ok = self.const_eval(guard)
                finally:
                    self.tenv = saved
                if not isinstance(ok, bool):
                    raise err(s.span, "a `comptime match` guard must be a compile-time Bool")
                if not ok:
                    continue
            lets = [A.ComptimeLocal(s.span, n, A.BoolLit(s.span, v) if isinstance(v, bool) else A.IntLit(s.span, v))
                    for n, v in binds.items() if isinstance(v, (int, bool))]
            return lets + list(body)
        return []

    def match_stmt(self, s: A.Match, ctx: Ctx) -> None:
        """`match` on Int/Bool/Optional values, as a Rust `match` (Mojo runs no case if none matches)."""
        if s.cases and s.cases[0][0] and s.cases[0][0][0].kind == "struct":
            self.struct_match(s, ctx)
            return
        code, t = self.expr(s.subject, ctx)
        if not (t.is_int or t == BOOL or (t.kind == "optional" and t.args[0].trivial)):
            raise err(s.span, f"match on {t} (Int, Bool and Optional of trivial values; structs with a struct "
                              "pattern)")
        subj = ctx.fresh("m")
        self.line(f"let {subj}: {t.rust()} = {code};", s.span)
        self.line(f"match {subj} {{", s.span)
        self.indent += 1
        exhaustive = False
        for pats, guard, body in s.cases:
            scope: dict[str, Var] = {}
            alts = []
            for pat in pats:
                alts.append(self.pattern(pat, t, scope, s.span))
            if len(alts) > 1 and scope:
                raise err(s.span, "`|` alternatives cannot bind names")
            ctx.scopes.append(scope)
            try:
                g = ""
                if guard is not None:
                    ctx.no_hoist += 1
                    try:
                        g = f" if {self.cond(guard, ctx)}"
                    finally:
                        ctx.no_hoist -= 1
                elif any(p.kind in ("wild", "name", "struct") for p in pats):
                    exhaustive = True  # struct patterns of binders are irrefutable
                self.line(f"{' | '.join(alts)}{g} => {{")
                self.indent += 1
                self.block(body, ctx)
                self.indent -= 1
                self.line("}")
            finally:
                ctx.scopes.pop()
        if not exhaustive:
            self.line("_ => {}")
        self.indent -= 1
        self.line("}")

    def struct_match(self, s: A.Match, ctx: Ctx) -> None:
        """A struct pattern of field binders is irrefutable: the first case runs, binding copies of the fields
        (later cases are unreachable)."""
        pats, guard, body = s.cases[0]
        pat = pats[0]
        if len(pats) != 1 or guard is not None:
            raise err(s.span, "a struct pattern case cannot have `|` alternatives or a guard")
        code, t = self.expr(s.subject, ctx)
        if t.kind != "struct":
            raise err(s.span, f"struct pattern on {t}")
        assert pat.value is not None
        pt = self.resolve_type(self.type_from_expr(pat.value))
        if pt != t:
            raise err(s.span, f"pattern of type {pt} on a {t} value")
        ftypes = dict(self.structs[t.name].fields)
        self.line("{", s.span)
        self.indent += 1
        subj = ctx.fresh("m")
        by_ref = isinstance(s.subject, A.Name) and not self.is_copy_type(t)
        self.line(f"let {subj} = {'&' if by_ref and not code.startswith('&') else ''}{code};", s.span)
        scope: dict[str, Var] = {}
        for fname, b, var in pat.fields:
            if fname not in ftypes:
                raise err(s.span, f"`{t.name}` has no field `{fname}`")
            if b == "_":
                continue
            ft = ftypes[fname]
            if not self.is_copy_type(ft):
                raise err(s.span, f"binding field `{fname}` of type {ft} in a pattern (only trivially copyable fields)")
            self.line(f"let {'mut ' if var else ''}{rname(b)}: {ft.rust()} = {subj}.{rname(fname)};", s.span)
            scope[b] = Var(rname(b), ft, "local" if var else "loopvar", mutable=var)
        ctx.scopes.append(scope)
        try:
            self.block(body, ctx)
        finally:
            ctx.scopes.pop()
        self.indent -= 1
        self.line("}")

    def pattern(self, pat: A.Pattern, t: RType, scope: dict[str, Var], sp: Span) -> str:
        if pat.kind == "wild":
            return "_"
        if pat.kind == "name":
            scope[pat.name] = Var(rname(pat.name), t, "loopvar", mutable=False)
            return rname(pat.name)
        if pat.kind == "literal":
            assert pat.value is not None
            if t.kind == "optional":
                raise err(sp, "literal pattern on an Optional")
            v = self.const_eval(pat.value)
            if isinstance(v, bool):
                if t != BOOL:
                    raise err(sp, f"Bool pattern on {t}")
                return "true" if v else "false"
            if not t.is_int:
                raise err(sp, f"integer pattern on {t}")
            info = t.int_info
            if not info.min <= v <= info.max:
                raise err(sp, f"pattern {v} does not fit in {t}")
            return f"{v}{info.rust}" if v >= 0 else f"-{-v}{info.rust}"
        if pat.kind == "struct":
            assert pat.value is not None
            pt = self.resolve_type(self.type_from_expr(pat.value))
            if pt != t:
                raise err(sp, f"pattern of type {pt} on a {t} value")
            ftypes = dict(self.structs[t.name].fields)
            parts = []
            for fname, b, var in pat.fields:
                if fname not in ftypes:
                    raise err(sp, f"`{t.name}` has no field `{fname}`")
                if b == "_":
                    continue
                scope[b] = Var(rname(b), ftypes[fname], "local" if var else "loopvar", mutable=var)
                parts.append(f"{rname(fname)}: {'mut ' if var else ''}{rname(b)}")
            return f"{t.rust()} {{ {', '.join(parts + ['..'])} }}"
        if pat.kind == "case":
            if t.kind != "optional":
                raise err(sp, f"`.{pat.name}` pattern on {t}")
            if pat.name == "None" and not pat.binders:
                return "None"
            if pat.name == "Some" and len(pat.binders) == 1:
                b = pat.binders[0]
                if b == "_":
                    return "Some(_)"
                scope[b] = Var(rname(b), t.args[0], "loopvar", mutable=False)
                return f"Some({rname(b)})"
            raise err(sp, f"`.{pat.name}` pattern")
        raise err(sp, "pattern")

    def list_comp(self, e: A.ListComp, ctx: Ctx, want: Optional[RType]) -> tuple[str, RType]:
        """`[f(x) for x in xs if p(x)]` as a loop. Without a filter the loop invariant states the result exactly:
        `r[j] == f(xs[j])` (when `f` is pure); with a filter only the length bound is stated."""
        if ctx.in_spec:
            raise err(e.span, "comprehension in a spec")
        if ctx.no_hoist:
            raise err(e.span, "comprehension inside a condition; bind it to a variable first")
        if isinstance(e.iter, A.Call) and isinstance(e.iter.func, A.Name) and e.iter.func.id == "range" \
                and ctx.lookup("range") is None and 1 <= len(e.iter.args) <= 2 and not e.iter.kwargs:
            return self.range_comp(e, ctx, want)
        root = e.iter
        while isinstance(root, A.Attribute):
            root = root.value
        if not isinstance(root, A.Name):
            # over an expression (evaluated once): the general loop, which proves nothing about the result
            return self.exec_comp(A.Comp(e.span, "list", None, e.elt, [(e.var, e.iter, e.cond)]), ctx, want)
        src, st = self.expr(e.iter, ctx)
        if st.kind not in ("list", "array"):
            raise err(e.iter.span, f"comprehension over {st}")
        et = st.args[0]
        if not self.is_copy_type(et):
            raise err(e.iter.span, "comprehension over non-trivial elements")
        out_t = want.args[0] if want is not None and want.kind == "list" else None
        r, n, k = ctx.fresh("lc"), ctx.fresh("n"), ctx.fresh("k")
        x = rname(e.var)
        # element code and type, with x bound to the current element
        ctx.scopes.append({e.var: Var(x, et, "loopvar", mutable=False)})
        ctx.frozen.add(root.id)
        try:
            saved_pre = ctx.pre
            ctx.pre = []
            elt_code, elt_t = self.expr(e.elt, ctx, want=out_t, consume=True)
            cond_code = self.cond(e.cond, ctx) if e.cond is not None else None
            inner_pre, ctx.pre = ctx.pre, saved_pre
            if inner_pre:
                raise err(e.span, "comprehension element or condition that can raise")
        finally:
            ctx.frozen.discard(root.id)
            ctx.scopes.pop()
        closures = None
        rt = list_of(out_t or elt_t)
        if out_t is not None and elt_t != out_t:
            raise err(e.elt.span, f"comprehension element {elt_t}, expected {out_t}")
        inv = [f"{k} <= {n}", f"{n} == {src}.len()"]
        if cond_code is None:
            inv.append(f"{r}@.len() == {k} as int")
        if cond_code is None and not ctx.wrapping:
            # exact element spec when the element expression is pure (wrapping arithmetic has no translation here)
            j = ctx.fresh("j")
            spec_scope = {e.var: Var(f"{src}@[{j}]", et, "loopvar", mutable=False)}
            saved = (ctx.in_spec, ctx.spec_clause)
            ctx.in_spec, ctx.spec_clause = True, "invariant"
            ctx.scopes.append(spec_scope)
            try:
                spec_elt, _ = self.expr(e.elt, ctx)
                lhs = f"({r}@[{j}] as int)" if elt_t.is_int else f"{r}@[{j}]"
                inv.append(f"forall|{j}: int| 0 <= {j} < {k} ==> #[trigger] {lhs} == {spec_elt}")
            except TranslateError:
                pass
            finally:
                ctx.scopes.pop()
                ctx.in_spec, ctx.spec_clause = saved
        elif cond_code is not None:
            inv.append(f"{r}@.len() <= {k} as int")
            closures = self.comp_closures(e, et, rt.args[0], ctx)
            if closures is not None:
                pf, mf = closures
                # exact: the result is the filtered, mapped prefix (vstd `Seq::filter` / `map_values`)
                inv.append(f"{r}@ == {src}@.subrange(0, {k} as int).filter({pf}).map_values({mf})")
                filt_hint = (f"proof {{ assert({src}@.subrange(0, {k} as int + 1).drop_last() =~= "
                             f"{src}@.subrange(0, {k} as int)); reveal_with_fuel(Seq::filter, 1); }}")
                push_hint = (f"proof {{ assert({r}@ =~= {src}@.subrange(0, {k} as int).filter({pf})"
                             f".push({x}).map_values({mf})); }}")
        pre = [f"let mut {r}: {rt.rust()} = Vec::new();",
               f"let {n}: usize = {src}.len();",
               f"let mut {k}: usize = 0;",
               f"while {k} < {n}",
               "    invariant"]
        pre += [f"        {c}," for c in inv]
        pre += [f"    decreases {n} - {k},", "{",
                f"    let {x}: {et.rust()} = {src}[{k}];"]
        if cond_code is None:
            pre.append(f"    {r}.push({elt_code});")
        elif closures is not None:
            pre.append(f"    {filt_hint}")
            pre.append(f"    if {cond_code} {{ {r}.push({elt_code}); {push_hint} }}")
        else:
            pre.append(f"    if {cond_code} {{ {r}.push({elt_code}); }}")
        pre += [f"    {k} = {k} + 1;", "}"]
        if closures is not None:
            pre.append(f"proof {{ assert({src}@.subrange(0, {n} as int) =~= {src}@); }}")
        for ln in pre:
            ctx.pre.append((ln, e.span if ln is pre[0] else None))
        return r, rt

    def exec_comp(self, e: A.Comp, ctx: Ctx, want: Optional[RType]) -> tuple[str, RType]:
        """A set or dict comprehension, or one with several clauses, in executable code: nested loops in clause order
        (each iterable evaluated once per enclosing iteration, then the condition, then the key and the element,
        as in Mojo). The loops state only their bounds: nothing is proved about the result's contents."""
        sp = e.span
        if ctx.in_spec:
            raise err(sp, f"a {e.kind} comprehension in a spec" if e.kind != "list"
                      else "a comprehension with several clauses in a spec")
        if ctx.no_hoist:
            raise err(sp, "comprehension inside a condition; bind it to a variable first")
        want_k = want.kind if want is not None else None
        out_et = want.args[0] if want_k == {"list": "list", "set": "set", "dict": "dict"}[e.kind] else None
        out_vt = want.args[1] if want_k == "dict" and e.kind == "dict" else None
        r = ctx.fresh("cm")
        wf = f", {r}.wf()" if e.kind in ("set", "dict") else ""  # the Set/Dict model's invariant, kept by insert
        body: list[str] = []
        types: dict[str, RType] = {}
        pushed = 0
        saved_pre = ctx.pre

        def pure(code_t: tuple[str, RType], what: A.Expr) -> tuple[str, RType]:
            if ctx.pre:
                raise err(what.span, "comprehension element, condition or iterable that can raise")
            return code_t

        try:
            ctx.pre = []
            depth = 0
            for var, it, cond in e.clauses:
                ind = "    " * depth
                x = ctx.fresh("cv")
                if isinstance(it, A.Call) and isinstance(it.func, A.Name) and it.func.id == "range" \
                        and ctx.lookup("range") is None and 1 <= len(it.args) <= 2 and not it.kwargs:
                    lo_e, hi_e = (it.args[0], it.args[1]) if len(it.args) == 2 else (A.IntLit(sp, 0), it.args[0])
                    lo, lt = pure(self.expr(lo_e, ctx, want=INT), lo_e)
                    hi, ht = pure(self.expr(hi_e, ctx, want=INT), hi_e)
                    if lt != INT or ht != INT:
                        raise err(it.span, "range() bounds of a comprehension must be Int")
                    a, b = ctx.fresh("lo"), ctx.fresh("hi")
                    inv = f"{a} <= {x} <= {b}" + wf
                    if isinstance(lo_e, A.IntLit):
                        inv += f", {a} == {lo}"  # loops forget the facts before them (Verus loop isolation)
                    if isinstance(hi_e, A.IntLit) and isinstance(lo_e, A.IntLit) and lo_e.value <= hi_e.value:
                        inv += f", {b} == {hi}"
                    body += [f"{ind}let {a}: i64 = {lo};", f"{ind}let {b}: i64 = if {hi} < {a} {{ {a} }} else {{ {hi} }};",
                             f"{ind}let mut {x}: i64 = {a};", f"{ind}while {x} < {b}",
                             f"{ind}    invariant {inv},", f"{ind}    decreases {b} - {x},", f"{ind}{{",
                             f"{ind}    let {x}_v: i64 = {x};", f"{ind}    {x} = {x} + 1;"]
                    ctx.scopes.append({var: Var(f"{x}_v", INT, "loopvar", mutable=False)})
                else:
                    src_code, st = pure(self.expr(it, ctx), it)
                    if st.kind not in ("list", "array"):
                        raise err(it.span, f"comprehension over {st}")
                    et = st.args[0]
                    src, n, k = ctx.fresh("cs"), ctx.fresh("n"), ctx.fresh("k")
                    if isinstance(it, A.Name) or isinstance(it, A.Attribute):
                        body.append(f"{ind}let {src} = &{src_code};")  # a place: borrowed (it cannot change here)
                    else:
                        body.append(f"{ind}let {src} = {src_code};")  # evaluated once
                    body += [f"{ind}let {n}: usize = {src}.len();", f"{ind}let mut {k}: usize = 0;",
                             f"{ind}while {k} < {n}", f"{ind}    invariant {k} <= {n}, {n} == {src}.len(){wf},",
                             f"{ind}    decreases {n} - {k},", f"{ind}{{"]
                    if self.is_copy_type(et):
                        body.append(f"{ind}    let {x}: {et.rust()} = {src}[{k}];")
                        ctx.scopes.append({var: Var(x, et, "loopvar", mutable=False)})
                    else:
                        body.append(f"{ind}    let {x}: &{et.rust()} = &{src}[{k}];")
                        ctx.scopes.append({var: Var(x, et, "read", mutable=False)})
                    body.append(f"{ind}    {k} = {k} + 1;")
                pushed += 1
                depth += 1
                if cond is not None:
                    c = self.cond(cond, ctx)
                    if ctx.pre:
                        raise err(cond.span, "comprehension condition that can raise")
                    body.append(f"{'    ' * depth}if {c} {{")
                    depth += 1
            ind = "    " * depth
            if e.kind == "dict":
                assert e.key is not None
                kc, kt = pure(self.expr(e.key, ctx, want=out_et, consume=True), e.key)
                vc, vt = pure(self.expr(e.elt, ctx, want=out_vt, consume=True), e.elt)
                kt = STRING if kt == SSTR else kt
                if (out_et is not None and kt != out_et) or (out_vt is not None and vt != out_vt):
                    raise err(sp, f"dict comprehension entry {kt}: {vt}, expected {out_et}: {out_vt}")
                rt = want if want_k == "dict" else self.simple_collection("Dict", [kt, vt], sp)
                body.append(f"{ind}{r}.insert({kc}, {vc});")
            else:
                ec, et_ = pure(self.expr(e.elt, ctx, want=out_et, consume=True), e.elt)
                et_ = STRING if et_ == SSTR and e.kind == "set" else et_
                if out_et is not None and et_ != out_et:
                    raise err(e.elt.span, f"comprehension element {et_}, expected {out_et}")
                if e.kind == "set":
                    rt = want if want_k == "set" else self.simple_collection("Set", [et_], sp)
                    body.append(f"{ind}let _ = {r}.insert({ec});")
                else:
                    rt = list_of(et_)
                    body.append(f"{ind}{r}.push({ec});")
            for d in range(depth - 1, -1, -1):
                body.append(f"{'    ' * d}}}")
        finally:
            for _ in range(pushed):
                ctx.scopes.pop()
            ctx.pre = saved_pre
        new = "Vec::new()" if rt.kind == "list" else f"{rt.rust().split('<')[0]}::new()"
        ctx.pre.append((f"let mut {r}: {rt.rust()} = {new};", sp))
        for ln in body:
            ctx.pre.append((ln, None))
        return r, rt

    def simple_collection(self, name: str, args: list[RType], sp: Span) -> RType:
        """`Set[T]` / `Dict[K, V]` of integer, Bool or String types (the key types register their Rust models)."""
        def tref(t: RType) -> A.TypeRef:
            if t == STRING:
                return A.TypeRef("String", [], sp)
            if t == BOOL:
                return A.TypeRef("Bool", [], sp)
            if t.is_int:
                return A.TypeRef(t.name, [], sp)
            raise err(sp, f"cannot infer the comprehension's type from {t} (annotate the variable)")
        return self.resolve_type(A.TypeRef(name, [tref(t) for t in args], sp))

    def range_comp(self, e: A.ListComp, ctx: Ctx, want: Optional[RType]) -> tuple[str, RType]:
        """`[f(i) for i in range(a, b) if p(i)]`: a loop over the Ints a..b-1. Without a filter the invariant states
        the result exactly (`r[j] == f(a + j)`, when `f` is pure); with one, only a length bound."""
        args = e.iter.args  # type: ignore[union-attr]
        lo_e, hi_e = (args[0], args[1]) if len(args) == 2 else (A.IntLit(e.span, 0), args[0])
        lo, lt = self.expr(lo_e, ctx, want=INT)
        hi, ht = self.expr(hi_e, ctx, want=INT)
        if lt != INT or ht != INT:
            raise err(e.iter.span, "range() bounds of a comprehension must be Int")
        out_t = want.args[0] if want is not None and want.kind == "list" else None
        r, a, b, i = ctx.fresh("lc"), ctx.fresh("lo"), ctx.fresh("hi"), ctx.fresh("i")
        ctx.scopes.append({e.var: Var(i, INT, "loopvar", mutable=False)})
        try:
            saved_pre = ctx.pre
            ctx.pre = []
            elt_code, elt_t = self.expr(e.elt, ctx, want=out_t, consume=True)
            cond_code = self.cond(e.cond, ctx) if e.cond is not None else None
            inner_pre, ctx.pre = ctx.pre, saved_pre
            if inner_pre:
                raise err(e.span, "comprehension element or condition that can raise")
        finally:
            ctx.scopes.pop()
        if out_t is not None and elt_t != out_t:
            raise err(e.elt.span, f"comprehension element {elt_t}, expected {out_t}")
        rt = list_of(out_t or elt_t)
        inv = [f"{a} <= {i} <= {b}"]
        if isinstance(lo_e, A.IntLit):
            inv.append(f"{a} == {lo}")  # loops forget the facts before them (Verus loop isolation)
        if cond_code is None:
            inv.append(f"{r}@.len() == ({i} - {a}) as int")
        if cond_code is None and not ctx.wrapping:  # wrapping arithmetic has no exact spec translation here
            j = ctx.fresh("j")
            saved = (ctx.in_spec, ctx.spec_clause)
            ctx.in_spec, ctx.spec_clause = True, "invariant"
            ctx.scopes.append({e.var: Var(f"({a} as int + {j})", SPECINT, "loopvar", mutable=False)})
            try:
                spec_elt, _ = self.expr(e.elt, ctx)
                lhs = f"({r}@[{j}] as int)" if elt_t.is_int else (f"{r}@[{j}]@" if elt_t.kind == "string" else f"{r}@[{j}]")
                inv.append(f"forall|{j}: int| 0 <= {j} < {i} - {a} ==> #[trigger] {lhs} == {spec_elt}")
            except TranslateError:
                pass
            finally:
                ctx.scopes.pop()
                ctx.in_spec, ctx.spec_clause = saved
        elif cond_code is not None:
            inv.append(f"{r}@.len() <= ({i} - {a}) as int")
        pre = [f"let mut {r}: {rt.rust()} = Vec::new();",
               f"let {a}: i64 = {lo};",
               f"let {b}: i64 = if {hi} < {a} {{ {a} }} else {{ {hi} }};",
               f"let mut {i}: i64 = {a};",
               f"while {i} < {b}",
               "    invariant"]
        pre += [f"        {c}," for c in inv]
        pre += [f"    decreases {b} - {i},", "{"]
        if cond_code is None:
            pre.append(f"    {r}.push({elt_code});")
        else:
            pre.append(f"    if {cond_code} {{ {r}.push({elt_code}); }}")
        pre += [f"    {i} = {i} + 1;", "}"]
        for ln in pre:
            ctx.pre.append((ln, e.span if ln is pre[0] else None))
        return r, rt

    def comp_closures(self, e: A.ListComp, et: RType, out_t: RType, ctx: Ctx) -> Optional[tuple[str, str]]:
        """Spec closures `|x| cond` and `|x| elt` for a filtered comprehension (None if not expressible)."""
        p = ctx.fresh("x")
        saved = (ctx.in_spec, ctx.spec_clause)
        ctx.in_spec, ctx.spec_clause = True, "invariant"
        ctx.scopes.append({e.var: Var(p, et, "loopvar", mutable=False)})
        try:
            assert e.cond is not None
            c = self.cond(e.cond, ctx)
            f, ft = self.expr(e.elt, ctx)
        except TranslateError:
            return None
        finally:
            ctx.scopes.pop()
            ctx.in_spec, ctx.spec_clause = saved
        if out_t.is_int and ft.is_integral:
            f = f"({f}) as {out_t.rust()}"  # the pushed value is in range (the push proves it)
        elif ft != out_t:
            return None
        return f"|{p}: {et.rust()}| {c}", f"|{p}: {et.rust()}| {f}"

    def comptime_bool(self, e: A.Expr) -> bool:
        v = self.const_eval(e)
        if not isinstance(v, bool):
            raise err(e.span, "comptime condition must be a Bool")
        return v

    def comptime_for(self, s: A.ComptimeFor, ctx: Ctx) -> None:
        """`comptime for i in range(...)`: unrolled, with `i` a compile-time value in each copy."""
        it = s.iter
        if isinstance(it, A.Name) and isinstance(self.tenv.get(it.id), tuple):
            values = list(self.tenv[it.id])  # a variadic parameter pack
        else:
            if not (isinstance(it, A.Call) and isinstance(it.func, A.Name) and it.func.id == "range"):
                raise err(it.span, "comptime for over range(...) only")
            bounds = [self.const_eval(a) for a in it.args]
            if any(isinstance(b, bool) for b in bounds) or not 1 <= len(bounds) <= 3:
                raise err(it.span, "comptime range bounds must be integers")
            values = list(range(*bounds))
        if len(values) > 4096:
            raise err(it.span, "comptime for with more than 4096 iterations")
        for v in values:
            ctx.cvals.append({s.target: v})
            self.line("{", s.span)
            self.indent += 1
            try:
                self.block(s.body, ctx)
            finally:
                ctx.cvals.pop()
            self.indent -= 1
            self.line("}")

    def return_stmt(self, s: A.Return, ctx: Ctx) -> None:
        sp = s.span
        self.no_pending_exit(ctx, sp, "`return`")
        sig = ctx.sig
        assert sig is not None
        if sig.is_init:
            if s.value is not None:
                raise err(sp, "`return value` in `__init__`")
            if not (ctx.init and ctx.init.built):
                raise err(sp, "`return` before every field is initialized")
            value = "m2v_self"
        elif sig.out_param:
            if s.value is not None:
                # `return v` with an `out` argument: v is the result (observed, Mojo 1.2: it replaces the argument)
                self.stmt(A.Assign(sp, A.Name(sp, sig.out_param), s.value), ctx)
            value = rname(sig.out_param)
        elif s.value is None:
            value = "()" if sig.raises else ""
        elif ctx.mode == "proof" and (sig.ret.is_integral or sig.ret.kind == "tuple"):
            saved_spec, ctx.in_spec = ctx.in_spec, True
            try:
                value = self.spec_coerce(s.value, ctx, sig.ret)  # proof values are mathematical
            finally:
                ctx.in_spec = saved_spec
        elif sig.ret.kind == "token":
            tv = self.token_var(s.value, ctx)
            if tv is not None:
                if not tv[2] or tv[1].conv in ("read", "mut"):
                    raise err(sp, "return a local token with `^`")
                value = tv[1].rust
            elif isinstance(s.value, A.Call) and isinstance(s.value.func, A.Name) and s.value.func.id in self.tokens:
                value = self.token_new(s.value, ctx)
            else:
                raise err(sp, "a token result is a local token (`t^`) or a new token")
            if ctx.mode == "exec":
                value = f"Tracked({value})"
        else:
            code, t = self.expr(s.value, ctx, want=sig.ret, consume=True)
            if t != sig.ret:
                raise err(sp, f"returning {t} from a function declared to return {sig.ret}")
            value = code
        if sig.raises:
            value = f"Ok({value})"
        finals = [f for f in ctx.try_stack if f.finally_]
        if finals and value:
            tmp = ctx.fresh("rv")
            self.line(f"let {tmp} = {value};", sp)
            value = tmp
        self.run_finallies(ctx, len(ctx.try_stack), sp)
        self.line(f"return {value};" if value else "return;", sp)

    def run_finallies(self, ctx: Ctx, upto: int, sp: Span, only: Optional[set[int]] = None) -> None:
        """Emit the `finally` bodies of try frames [0, upto) from innermost to outermost."""
        for i in range(upto - 1, -1, -1):
            f = ctx.try_stack[i]
            if only is not None and i not in only:
                continue
            if f.finally_:
                saved = ctx.try_stack
                ctx.try_stack = saved[:i]
                try:
                    self.block(f.finally_, ctx)
                finally:
                    ctx.try_stack = saved

    def tuple_assign(self, s: A.Assign, ctx: Ctx) -> None:
        assert isinstance(s.target, A.TupleLit)
        code, t = self.expr(s.value, ctx, consume=True)
        if t.kind != "tuple" or len(t.args) != len(s.target.elts):
            raise err(s.span, f"cannot unpack {t} into {len(s.target.elts)} targets")
        tmp = ctx.fresh("t")
        self.line(f"let {tmp}: {t.rust()} = {code};", s.span)
        ctx.scopes.append({tmp: Var(tmp, t, "local")})
        for k, tgt in enumerate(s.target.elts):
            if isinstance(tgt, A.Name) and tgt.id == "_":
                continue  # `_`: the element is evaluated (above) and dropped
            self.assign(tgt, A.Subscript(s.span, A.Name(s.span, tmp), [A.IntLit(s.span, k)]), ctx, s.span)
        ctx.scopes.pop()

    def assign(self, target: A.Expr, value: A.Expr, ctx: Ctx, sp: Span) -> None:
        st = ctx.init
        if st is not None and not st.built and isinstance(target, A.Attribute) \
                and isinstance(target.value, A.Name) and target.value.id == "self":
            # field initialization in __init__
            fname = target.attr
            ftypes = dict(st.fields)
            if fname not in ftypes:
                raise err(sp, f"`{st.struct}` has no field `{fname}`")
            if ctx.block_depth > 0 and fname not in st.assigned:
                raise err(sp, "initialize every field at the top level of `__init__` before branching")
            code, t = self.expr(value, ctx, want=ftypes[fname], consume=True)
            if t != ftypes[fname]:
                raise err(sp, f"field `{fname}` expects {ftypes[fname]}, got {t}")
            if fname in st.assigned:
                self.line(f"{st.assigned[fname]} = {code};", sp)
            else:
                local = f"m2v_f_{fname}"
                lt_rs = f"Tracked<{t.rust()}>" if t.kind == "token" else t.rust()  # ghost state: `Tracked<T>`
                self.line(f"let mut {local}: {lt_rs} = {code};", sp)
                st.assigned[fname] = local
            return
        if isinstance(target, A.Attribute) and not ctx.in_spec and isinstance(value, A.Call) \
                and isinstance(value.func, A.Name) and value.func.id == "ghost" and len(value.args) == 1 \
                and self.ghost_field_assign(target, value.args[0], ctx, sp):
            return
        if self.keyed_types and not ctx.in_spec and isinstance(target, A.Subscript) and len(target.index) == 1 \
                and target.kw is None and (self.peek_type(target.value, ctx) or UNIT).kind == "kdict":
            dt_ = self.peek_type(target.value, ctx)
            place_, _ = self.place(target.value, ctx)
            kc_, kty_ = self.expr(target.index[0], ctx, want=dt_.args[0], consume=True)
            vc_, vty_ = self.expr(value, ctx, want=dt_.args[1], consume=True)
            if kty_ != dt_.args[0] or vty_ != dt_.args[1]:
                raise err(sp, f"storing {kty_}: {vty_} in a Dict of {dt_.args[0]}: {dt_.args[1]}")
            k_, v_ = ctx.fresh("dk"), ctx.fresh("dv")
            self.line(f"let {k_}: {kty_.rust()} = {kc_};", sp)
            self.line(f"let {v_}: {vty_.rust()} = {vc_};", sp)
            self.line(f"{place_}.set({k_}, {v_});", sp)
            return
        if self.raw_hooks and not ctx.in_spec:
            root_ = target
            while isinstance(root_, A.Attribute):
                root_ = root_.value
            if self.is_raw_deref(root_, ctx):
                self.raw_assign(target, value, ctx, sp)  # `p[] = v`, `p[].field = v` through untracked memory
                return
        if isinstance(target, A.Subscript) and not ctx.in_spec and target.kw is None and len(target.index) == 1 \
                and not isinstance(target.index[0], A.Slice) and self.is_span_expr(target.value, ctx):
            r = self.span_of(target.value, ctx)
            assert r is not None
            base = self.span_base_exec(r, ctx, True, sp)
            ic = self.span_int(target.index[0], ctx)
            vc, vt = self.expr(value, ctx, want=r.et)
            if vt != r.et:
                raise err(sp, f"storing {vt} in a Span of {r.et}")
            iv, vv = ctx.fresh("si"), ctx.fresh("sv")
            self.line(f"let {iv}: i64 = {ic};", sp)
            self.line(f"let {vv}: {r.et.rust()} = {vc};", sp)
            self.line(f"m2v_span_set({base}, {r.off}, {r.len}, {iv}, {vv});", sp)
            return
        if isinstance(target, A.Name):
            v = ctx.lookup(target.id)
            if v is not None and v.conv == "cxresult":
                # inside an opened invariant: the raw compare-exchange Result (its Bool is read after the block)
                assert isinstance(value, A.Call) and isinstance(value.func, A.Attribute)
                code, _ = self.patomic_method(value.func, value, ctx)
                self.line(f"{v.rust} = {code[: -len('.is_ok()')]};", sp)
                return
            if v is not None and v.span is not None:
                raise err(sp, f"reassigning the Span `{target.id}`")
            if v is not None and v.conv == "spanref" and not ctx.in_spec:
                r, iv = getattr(v, "elem")
                base = self.span_base_exec(r, ctx, True, sp)
                vc, vt = self.expr(value, ctx, want=r.et)
                if vt != r.et:
                    raise err(sp, f"storing {vt} through a reference to {r.et}")
                tv = ctx.fresh("sv")
                self.line(f"let {tv}: {r.et.rust()} = {vc};", sp)
                self.line(f"m2v_span_set({base}, {r.off}, {r.len}, {iv}, {tv});", sp)
                return
            if v is None:
                raise err(sp, f"assignment to undeclared `{target.id}` (Mojo requires `var`)")
            if v.conv == "ghost":
                raise err(sp, f"`{target.id}` is ghost; update it with `{target.id} = ghost(...)`")
            if not v.mutable or v.conv in ("read", "loopvar", "bound", "result"):
                raise err(sp, f"cannot assign to immutable `{target.id}`")
            if target.id in ctx.frozen:
                raise err(sp, f"mutating `{target.id}` while it is borrowed (by a loop over it or a `ref` binding)")
            if ctx.pending:
                self.pending_use(target.id, True, ctx, sp)
            code, t = self.expr(self.float_literal_for(value, v.type), ctx, want=v.type, consume=True)
            if t != v.type:
                raise err(sp, f"cannot assign {t} to `{target.id}: {v.type}`")
            lhs = f"*{v.rust}" if v.conv == "mut" else v.rust
            self.line(f"{lhs} = {code};", sp)
            return
        if isinstance(target, A.Attribute):
            lhs, t = self.place(target, ctx)
            code, vt = self.expr(self.float_literal_for(value, t), ctx, want=t, consume=True)
            if vt != t:
                raise err(sp, f"cannot assign {vt} to field of type {t}")
            self.line(f"{lhs} = {code};", sp)
            return
        if isinstance(target, A.Subscript) and self.user_subscript(target, ctx, "__setitem__"):
            call = A.Call(sp, A.Attribute(sp, target.value, "__setitem__"), list(target.index) + [value])
            self.expr_stmt(call, ctx, sp)  # `x[i] = v` is `x.__setitem__(i, v)`
            return
        if isinstance(target, A.Subscript):
            pt0 = self.peek_type(target.value, ctx)
            if pt0 is not None and pt0.kind == "ptr":
                self.ptr_write(target, value, ctx, sp)
                return
        if isinstance(target, A.Subscript) and len(target.index) == 1:
            base0, bt0 = self.place(target.value, ctx)
            if bt0.kind == "dict":
                k, kt = self.expr(target.index[0], ctx, want=bt0.args[0], consume=bt0.args[0] == STRING)
                code, vt = self.expr(value, ctx, want=bt0.args[1], consume=True)
                if kt != bt0.args[0] or vt != bt0.args[1]:
                    raise err(sp, f"`d[{kt}] = {vt}` on {bt0}")
                tk, tv = ctx.fresh("key"), ctx.fresh("v")
                self.line(f"let {tk}: {kt.rust()} = {k};", sp)
                self.line(f"let {tv}: {vt.rust()} = {code};", sp)
                self.line(f"{base0}.insert({tk}, {tv});", sp)
                return
        if isinstance(target, A.Subscript) and len(target.index) == 1 and isinstance(target.index[0], A.IntLit):
            bt0 = self.peek_type(target.value, ctx)
            if bt0 is not None and bt0.kind == "tuple":
                lhs, t = self.place(target, ctx)  # `t[0] = v`: a tuple field
                code, vt = self.expr(value, ctx, want=t, consume=True)
                if vt != t:
                    raise err(sp, f"cannot assign {vt} to a tuple element of type {t}")
                self.line(f"{lhs} = {code};", sp)
                return
        if isinstance(target, A.Subscript):
            base, bt = self.place(target.value, ctx)
            if bt.kind not in ("list", "array", "simd"):
                raise err(sp, f"subscript assignment on {bt}")
            if len(target.index) != 1:
                raise err(sp, "multi-dimensional subscript")
            idx = self.index_expr(target.index[0], ctx)
            code, vt = self.expr(value, ctx, want=bt.args[0], consume=True)
            if vt != bt.args[0]:
                raise err(sp, f"cannot store {vt} into {bt}")
            tmp = ctx.fresh("v")
            self.line(f"let {tmp} = {code};", sp)
            # the index is computed before the element is borrowed for the write (it may read the same list:
            # `m[i][len(m[i]) - 1] = v`); as before, after the value
            ix = ctx.fresh("ix")
            self.line(f"let {ix}: usize = {idx};", sp)
            if bt.kind in ("array", "simd"):
                self.line(f"{base}[{ix}] = {tmp};", sp)  # vstd deprecates array `set`
            else:
                self.line(f"{base}.set({ix}, {tmp});", sp)
            return
        raise err(sp, "unsupported assignment target")

    def place(self, e: A.Expr, ctx: Ctx) -> tuple[str, RType]:
        """An lvalue path: variable or field chain."""
        if isinstance(e, A.Name):
            v = ctx.lookup(e.id)
            if v is None:
                raise self.unknown_name(e.span, "name", e.id)
            if ctx.pending:
                self.pending_use(e.id, True, ctx, e.span)
            if e.id in ctx.frozen:
                raise err(e.span, f"mutating `{e.id}` while it is borrowed (by a loop over it or a `ref` binding)")
            if e.id == "self":
                if ctx.init is not None and not ctx.init.built:
                    raise err(e.span, "using `self` before every field is initialized")
                if v.conv == "read":
                    raise err(e.span, "cannot mutate `self` in a method with immutable self (use `mut self`)")
                return v.rust, v.type
            if v.conv in ("read", "loopvar", "bound", "result") or not v.mutable:
                raise err(e.span, f"cannot mutate immutable `{e.id}`")
            return (f"(*{v.rust})" if v.conv == "mut" and v.type.trivial else v.rust), v.type
        if isinstance(e, A.Attribute):
            base, bt = self.place(e.value, ctx)
            ft = self.field_type(bt, e.attr, e.span)
            return f"{base}.{rname(e.attr)}", ft
        if isinstance(e, A.Subscript) and len(e.index) == 1:
            base, bt = self.place(e.value, ctx)
            if bt.kind in ("list", "array", "simd"):
                # element places use Verus's mutable-reference indexing (docs/semantics-facts.md)
                idx = self.index_expr(e.index[0], ctx)
                root = _root_name(e.value)
                if not ctx.in_spec and root is not None and _pure_reads(e.index[0], root):
                    # `m[i % len(m)].append(x)`: Rust borrows `m` mutably before evaluating an index that
                    # reads it, so the index is computed first (it has no effects, so the order is unchanged)
                    tmp = ctx.fresh("ix")
                    ctx.pre.append((f"let {tmp}: usize = {idx};", e.span))
                    idx = tmp
                return f"{base}[{idx}]", bt.args[0]
            if bt.kind == "tuple" and isinstance(e.index[0], A.IntLit) and 0 <= e.index[0].value < len(bt.args):
                return f"{base}.{e.index[0].value}", bt.args[e.index[0].value]
        raise err(e.span, "unsupported assignment target")

    def field_type(self, t: RType, name: str, span: Span) -> RType:
        if t.kind != "struct":
            raise err(span, f"`{t}` has no field `{name}`")
        for fname, ft in self.structs[t.name].fields:
            if fname == name:
                return ft
        raise err(span, f"struct `{t.name}` has no field `{name}`")

    TESTING_NAMES = {"assert_true", "assert_false", "assert_equal", "assert_not_equal", "assert_raises", "TestSuite"}
    BIT_EXACT = {"bit_reverse": 0, "byte_swap": 1, "rotate_bits_left": 2, "rotate_bits_right": 3}
    BIT_NAMES = {"count_leading_zeros", "count_trailing_zeros", "pop_count", "bit_not", "bit_width", "log2_floor",
                 "log2_ceil", "next_power_of_two", "prev_power_of_two", *BIT_EXACT}

    def bit_exact(self, e: A.Call, ctx: Ctx, want: Optional[RType]) -> tuple[str, RType]:
        """bit_reverse, byte_swap, rotate_bits_left[shift], rotate_bits_right[shift] on an integer scalar: exact at
        run time (`m2v_bitop` on the bit pattern), opaque to proofs."""
        name, sp = e.func.id, e.span  # type: ignore[union-attr]
        rot = name.startswith("rotate")
        if len(e.args) != 1 or e.kwargs or len(e.params) != (1 if rot else 0) or ctx.in_spec:
            raise err(sp, f"{name}" + ("[shift](x)" if rot else "(x)") + " (in executable code)")
        shift = 0
        if rot:
            v = self.const_eval(e.params[0])
            if not isinstance(v, int) or isinstance(v, bool):
                raise err(sp, f"{name}[shift]: a compile-time Int")
            shift = v
        c, t = self.expr(e.args[0], ctx, want=want)
        if not t.is_int or t.int_info.bits > 64 or (name == "byte_swap" and t.int_info.bits % 8):
            raise err(sp, f"{name} of {t} (integer scalars up to 64 bits are modeled; SIMD vectors are not)")
        return (f"(m2v_bitop({self.BIT_EXACT[name]}u8, ({c}) as u64, {t.int_info.bits}u32, {shift}i64) as "
                f"{t.int_info.rust})"), t

    def _testing_call(self, e: A.Expr, ctx: Ctx, name: Optional[str] = None) -> Optional[A.Call]:
        if isinstance(e, A.Call) and isinstance(e.func, A.Name) and e.func.id in self.testing_names \
                and (name is None or e.func.id == name) and ctx.lookup(e.func.id) is None and not e.params:
            return e
        return None

    @staticmethod
    def _effect_free(e: A.Expr) -> bool:
        """No calls except `String(...)` conversions: evaluating it (or not) cannot be observed."""
        if isinstance(e, A.Call) and not (isinstance(e.func, A.Name) and e.func.id == "String"):
            return False
        for f in getattr(e, "__dataclass_fields__", {}):
            v = getattr(e, f)
            for x in (v if isinstance(v, list) else [v]):
                if isinstance(x, A.Expr) and not StatementsMixin._effect_free(x):
                    return False
        return True

    def testing_stmt(self, e: A.Expr, ctx: Ctx) -> Optional[A.Stmt]:
        """a `std.testing` assertion is the check its stdlib body makes (testing/testing.mojo): it raises
        exactly when the check fails. `assert_true(v)` is `if not v: raise E`; `assert_equal(a, b)` is
        `if a != b: raise E` (Mojo's `!=` on the argument types, as the stdlib body uses). `E` is
        `MojoError::assertion()`: proofs know nothing about its message, and showing it at run time stops the
        program as "not comparable" (Mojo's message has colors and the source location)."""
        suite = self.test_suite_stmt(e, ctx)
        if suite is not None:
            for m_ in ("", ".discover_tests", ".run"):
                self.apihits.add("testing.suite.TestSuite" + m_, "precise")
            return suite
        c = self._testing_call(e, ctx)
        if c is None or c.func.id in ("assert_raises", "TestSuite"):  # type: ignore[union-attr]
            return None
        name = c.func.id  # type: ignore[union-attr]
        self.apihits.add(f"testing.testing.{name}", "precise")
        n = 1 if name in ("assert_true", "assert_false") else 2
        kw = dict(c.kwargs)
        args = list(c.args)
        if "msg" in kw:
            args.append(kw.pop("msg"))
        if kw or not n <= len(args) <= n + 1:
            raise err(c.span, f"`{name}` with these arguments (location= or other keywords are not modeled)")
        if len(args) > n and not self._effect_free(args[n]):
            raise err(c.span, f"`{name}`'s message must not call functions (it is evaluated by Mojo, not here)")
        sp = c.span
        if name == "assert_true":
            test: A.Expr = A.UnaryOp(sp, "not", args[0])
        elif name == "assert_false":
            test = args[0]
        else:
            test = A.Compare(sp, args[0], ["!=" if name == "assert_equal" else "=="], [args[1]])
        return A.If(sp, test, [A.Raise(sp, A.Call(sp, A.Name(sp, "m2v_assertion_error"), []))], [])

    def test_suite_stmt(self, e: A.Expr, ctx: Ctx) -> Optional[A.Stmt]:
        """`TestSuite.discover_tests[__functions_in_module()]().run()` (testing/suite.mojo): runs every module
        function named `test_*`, in order, each failure recorded without stopping the others, then raises if one
        failed. The report it prints on success has timings, so the translation stops there "not comparable";
        the tests' own output before it is compared."""
        if not ("TestSuite" in self.testing_names and ctx.lookup("TestSuite") is None
                and isinstance(e, A.Call) and not e.args and not e.kwargs and isinstance(e.func, A.Attribute)
                and e.func.attr == "run" and isinstance(e.func.value, A.Call)):
            return None
        d = e.func.value
        if not (isinstance(d.func, A.Attribute) and d.func.attr == "discover_tests"
                and isinstance(d.func.value, A.Name) and d.func.value.id == "TestSuite" and not d.args
                and not d.kwargs and len(d.params) == 1 and isinstance(d.params[0], A.Call)
                and isinstance(d.params[0].func, A.Name) and d.params[0].func.id == "__functions_in_module"):
            return None
        sp = e.span
        failed = ctx.fresh("suite_failed")
        body: list[A.Stmt] = [A.VarDecl(sp, failed, None, A.BoolLit(sp, False))]
        for fd in self.m.decls:
            if not isinstance(fd, A.FuncDef) or not fd.name.startswith("test_") or "m2v_opaque" in fd.other_decorators:
                continue
            if fd.params or fd.ret is not None or fd.metaparams:
                raise err(fd.span, f"test function `{fd.name}` has a nonconforming signature (Mojo raises at "
                                   "discovery)")
            call = A.ExprStmt(sp, A.Call(sp, A.Name(sp, fd.name), []))
            body.append(A.Try(sp, [call], None, [A.Assign(sp, A.Name(sp, failed), A.BoolLit(sp, True))], [], [])
                        if fd.raises else call)
        body.append(A.If(sp, A.Name(sp, failed), [A.Raise(sp, A.Call(sp, A.Name(sp, "m2v_assertion_error"), []))], []))
        body.append(A.ExprStmt(sp, A.Call(sp, A.Name(sp, "m2v_opaque_stop"), [A.StrLit(sp, "TestSuite report")])))
        return A.If(sp, A.BoolLit(sp, True), body, [])

    def assert_raises_stmt(self, s: A.With, ctx: Ctx) -> Optional[A.Stmt]:
        """`with assert_raises([contains="lit"]): body` (testing/testing.mojo): the body must raise. An error is
        swallowed if `contains` is absent or occurs in its message, and propagates otherwise (`__exit__`
        returns False); a body that does not raise raises E ("Didn't raise")."""
        c = self._testing_call(s.ctx_expr, ctx, "assert_raises")
        if c is None:
            return None
        for m_ in ("", ".__init__", ".__enter__", ".__exit__"):
            self.apihits.add("testing.testing.assert_raises" + m_, "precise")
        sp = c.span
        kw = dict(c.kwargs)
        if c.args or set(kw) - {"contains"} or s.target is not None:
            raise err(sp, "assert_raises(...) with arguments other than contains=\"...\"")
        handler: list[A.Stmt] = [A.Pass(sp)]
        if "contains" in kw:
            lit = kw["contains"]
            if not isinstance(lit, A.StrLit):
                raise err(sp, "assert_raises(contains=...) must be a string literal")
            ev = ctx.fresh("asr_e")
            msg = A.Call(sp, A.Name(sp, "String"), [A.Name(sp, ev)])
            handler = [A.If(sp, A.UnaryOp(sp, "not", A.Compare(sp, lit, ["in"], [msg])),
                            [A.Raise(sp, A.Name(sp, ev))], [])]
            return A.Try(sp, s.body, ev, handler,
                         [A.Raise(sp, A.Call(sp, A.Name(sp, "m2v_assertion_error"), []))], [])
        return A.Try(sp, s.body, None, handler,
                     [A.Raise(sp, A.Call(sp, A.Name(sp, "m2v_assertion_error"), []))], [])

    def mut_variadic_call(self, e: A.Call, ctx: Ctx, sp: Span) -> bool:
        """A statement call of a function with a `mut *xs: T` parameter: the arguments are copied into a List, the
        function updates it, and each is written back after the call. Mojo requires the arguments to be distinct
        places, so this is the same as passing references; the callee must not raise (the write-back would be
        skipped)."""
        if not (isinstance(e.func, A.Name) and ctx.lookup(e.func.id) is None and e.func.id in self.fns
                and len(self.fns[e.func.id]) == 1):
            return False
        sig = self.fns[e.func.id][0]
        vi = next((i for i, p in enumerate(sig.params) if p.kind == "variadic" and p.conv == "mut"), None)
        if vi is None:
            return False
        if sig.raises:
            raise err(sp, "a `mut` variadic argument of a raising function")
        if ctx.in_spec or e.kwargs:
            raise err(sp, "a `mut` variadic call with keyword arguments or in a specification")
        packed = e.args[vi:]
        if not all(isinstance(a, A.Name) for a in packed) or len({a.id for a in packed}) != len(packed):
            raise err(sp, "`mut` variadic arguments must be distinct variables")
        et = sig.params[vi].type.args[0]
        tmp = f"m2v_mv_{sp.line}_{sp.col}"
        copy = (lambda x: x) if self.is_copy_type(et) else (lambda x: A.Call(sp, A.Attribute(sp, x, "copy"), []))
        lt = list_of(et)
        codes = [self.expr(copy(a), ctx, want=et, consume=True)[0] for a in packed]
        self.line(f"let mut {tmp}: {lt.rust()} = vec![{', '.join(codes)}];" if codes
                  else f"let mut {tmp}: {lt.rust()} = Vec::new();", sp)
        ctx.declare(tmp, Var(tmp, lt, "local"))
        self.expr_stmt(replace(e, args=list(e.args[:vi]) + [A.Name(sp, tmp)]), ctx, sp, packed_ok=True)
        for k, a in enumerate(packed):
            self.stmt(A.Assign(sp, a, copy(A.Subscript(sp, A.Name(sp, tmp), [A.IntLit(sp, k)]))), ctx)
        return True

    def expr_stmt(self, e: A.Expr, ctx: Ctx, sp: Span, packed_ok: bool = False) -> None:
        if isinstance(e, A.Call) and not packed_ok and self.mut_variadic_call(e, ctx, sp):
            return
        if isinstance(e, A.Call) and isinstance(e.func, A.Attribute) and e.func.attr == "swap_elements" \
                and len(e.args) == 2 and not e.kwargs and not ctx.in_spec and isinstance(e.func.value, A.Name) \
                and self.is_span_expr(e.func.value, ctx):
            # Span.swap_elements (std/collections/span.mojo): both indices must be in bounds (an obligation of the swap)
            s_ = e.func.value
            a, b = self.hoist_operands(list(e.args), ctx, sp)
            for x in (a, b):
                if not isinstance(x, A.Name) and not isinstance(x, A.IntLit):
                    a, b = self.hoist_operands([a, b], ctx, sp)
            ln = A.Call(sp, A.Name(sp, "len"), [s_], [])
            msg = A.Call(sp, A.Name(sp, "String"), [A.StrLit(sp, "index out of bounds (length: "), ln,
                                                     A.StrLit(sp, ", a: "), a, A.StrLit(sp, ", b: "), b,
                                                     A.StrLit(sp, ")")], [])
            tmp = f"swap_tmp_{sp.line}_{sp.col}"
            body = [A.If(sp, A.BoolOp(sp, "or", [A.Compare(sp, a, [">"], [ln]), A.Compare(sp, b, [">"], [ln])]),
                         [A.Raise(sp, A.Call(sp, A.Name(sp, "Error"), [msg], []))], []),
                    A.VarDecl(sp, tmp, None, A.Subscript(sp, s_, [a])),
                    A.Assign(sp, A.Subscript(sp, s_, [a]), A.Subscript(sp, s_, [b])),
                    A.Assign(sp, A.Subscript(sp, s_, [b]), A.Name(sp, tmp))]
            for st in body:
                self.stmt(st, ctx)
            return
        if isinstance(e, A.Call) and isinstance(e.func, A.Name) and e.func.id == "vectorize" \
                and ctx.lookup("vectorize") is None and self.vectorize_imported and not ctx.in_spec:
            self.vectorize_stmt(e, ctx, sp)
            return
        if isinstance(e, A.Call) and isinstance(e.func, A.Name) and e.func.id == "print" and not ctx.in_spec \
                and ctx.lookup("print") is None and "print" not in self.fns and "print" not in self.generic_fns:
            self.print_call(e, ctx, sp)
            return
        if isinstance(e, A.Call) and isinstance(e.func, A.Name) and e.func.id == "abort" and self.abort_imported \
                and ctx.lookup("abort") is None and not ctx.in_spec:
            # Mojo's abort() stops the program: like an out-of-bounds index, verification must show that it is
            # never reached (Verus's `unreached()`)
            if e.kwargs or len(e.args) > 1 or (e.args and not isinstance(e.args[0], A.StrLit)):
                raise err(sp, "abort() takes at most a string literal message")
            self.line("proof { assert(false); }" if ctx.mode == "exec" else "assert(false);", sp)
            if ctx.mode == "exec":
                msg = e.args[0].value if e.args else ""
                self.line(f"mojo_abort({json.dumps(msg)});", sp)
            return
        if not isinstance(e, (A.Call, A.Await)):
            if ctx.mode != "exec" or ctx.in_spec:
                raise err(sp, "expression statement without effect")
            # Mojo evaluates the expression and drops its value; its obligations (bounds, overflow) stay
            code, t = self.expr(e, ctx)
            self.line(f"let _ = {code};", sp)
            return
        code, t = self.expr(e, ctx)
        self.line(f"{code};", sp)
        if ctx.mode == "exec" and isinstance(e, A.Call) and isinstance(e.func, A.Name) and e.func.id in self.fns \
                and all("m2v_never" in g.decl.other_decorators for g in self.fns[e.func.id]):
            # a `-> Never` function returned normally: impossible (its postcondition is `false`)
            self.line("return unreached();", sp)

    def print_call(self, e: A.Call, ctx: Ctx, sp: Span) -> None:
        self.apihits.add("io.io.print", "precise")
        kw = dict(e.kwargs)
        if set(kw) - {"sep", "end"}:
            raise err(sp, "print() keyword arguments other than sep/end")
        sep = kw.get("sep")
        end = kw.get("end")
        for name, v in (("sep", sep), ("end", end)):
            if v is not None and not isinstance(v, A.StrLit):
                raise err(sp, f"print({name}=...) must be a string literal")
        sep_s = sep.value if isinstance(sep, A.StrLit) else " "
        end_s = end.value if isinstance(end, A.StrLit) else "\n"
        # Mojo evaluates every argument before printing anything.
        values: list[Optional[tuple[str, RType]]] = []
        args = list(e.args)
        for i, a in enumerate(args):
            dt = self.dtype_value(a, ctx) if not isinstance(a, A.StrLit) else None
            if dt is not None and (not isinstance(a, A.Name) or ctx.lookup(a.id) is None):
                args[i] = A.StrLit(a.span, self.DTYPE_NAMES[dt.rust()])  # a DType prints its name
        e = replace(e, args=args)
        for a in e.args:
            if isinstance(a, A.StrLit):
                values.append(None)
                continue
            if not ctx.in_spec and self.is_span_expr(a, ctx):
                values.append(self.span_print_arg(a, ctx, sp))
                continue
            code, t = self.expr(a, ctx)
            tmp = ctx.fresh("p")
            borrow = "" if self.is_copy_type(t) else "&"
            self.line(f"let {tmp} = {borrow}{code};", sp)
            values.append((tmp, t))
        for i, (a, val) in enumerate(zip(e.args, values)):
            if i:
                self.line(f"mojo_print_str({rust_str(sep_s)});", sp)
            if val is None:
                assert isinstance(a, A.StrLit)
                self.line(f"mojo_print_str({rust_str(a.value)});", sp)
                continue
            code, t = val
            if t is None:  # a Span, printed by its element printer (`span_print_arg`)
                self.line(code, sp)
            elif t.is_int:
                self.line(f"mojo_print_{t.int_info.rust}({code});", sp)
            elif t == BOOL:
                self.line(f"mojo_print_bool({code});", sp)
            elif t == ERROR:
                self.line(f"mojo_print_error({code});", sp)
            elif t.kind == "string":
                self.line(f"mojo_print_mstring({code});", sp)
            elif t.kind == "float":
                self.line(f"mojo_print_{t.rust()}({code});", sp)
            elif t.kind == "simd":
                et = t.args[0]
                pf = "mojo_print_bool" if et == BOOL else f"mojo_print_{et.rust()}"
                self.line('mojo_print_str("[");', sp)
                for k in range(int(t.name)):
                    if k:
                        self.line('mojo_print_str(", ");', sp)
                    self.line(f"{pf}({code}[{k}]);", sp)
                self.line('mojo_print_str("]");', sp)
            elif t.kind == "list":
                self.line(f"{self.list_printer(t, a.span)}(&{code});", sp)
            elif t.kind in ("struct", "optional", "dtype", "codepoint", "tuple"):
                w = ctx.fresh("w")
                saved_pre, ctx.pre = ctx.pre, []
                self.write_code(f"&mut {w}", code, t, ctx, a.span)
                lines, ctx.pre = ctx.pre, saved_pre
                self.line(f"let mut {w} = MString::empty();", sp)
                for ln, lsp in lines:
                    self.line(ln, lsp or sp)
                self.line(f"mojo_print_mstring(&{w});", sp)
            else:
                raise err(a.span, f"print() of {t}")
        if end_s:
            self.line(f"mojo_print_str({rust_str(end_s)});", sp)

    def span_print_arg(self, a: A.Expr, ctx: Ctx, sp: Span) -> tuple[str, None]:
        """A Span argument of `print`: Mojo writes `[e0, e1]`, with String elements unquoted (probed, Mojo 1.2). The
        window is fixed when the argument is evaluated; printing it is a trusted printer with no postcondition."""
        r = self.span_of(a, ctx)
        if r is None:
            raise err(a.span, "print() of this Span")
        et = r.et
        name = f"m2v_print_span_{et.rust()}"
        if name not in self.simd_fns:
            if et == STRING:
                pr = "mojo_print_mstring(&s[k])"
            elif et == BOOL:
                pr = "mojo_print_bool(s[k])"
            elif et.is_int:
                pr = f"mojo_print_{et.int_info.rust}(s[k])"
            else:
                raise err(a.span, f"print() of a Span of {et}")
            self.simd_fns[name] = (f"#[verifier::external_body]\nfn {name}(s: &[{et.rust()}], off: i64, n: i64) {{\n"
                                   f"    mojo_print_str(\"[\");\n    let mut k = off as usize;\n"
                                   f"    while k < (off + n) as usize {{\n        if k > off as usize {{ mojo_print_str(\", \"); }}\n"
                                   f"        {pr};\n        k += 1;\n    }}\n    mojo_print_str(\"]\");\n}}\n")
        base = self.span_base_exec(r, ctx, False, sp)
        o, n = ctx.fresh("po"), ctx.fresh("pn")
        self.line(f"let {o}: i64 = {r.off};", sp)
        self.line(f"let {n}: i64 = {r.len};", sp)
        return f"{name}({base}, {o}, {n});", None

    # proved prelude lemmas over `int` that `use_lemma` may name directly (name -> argument count)
    PRELUDE_LEMMAS = {"lemma_floor_from_trunc": 2, "lemma_trunc_rem": 2, "lemma_wrap_i64_id": 1, "lemma_ceil_from_floor": 2,
                      "lemma_mod_add_mod": 3, "lemma_mod_below_twice": 2, "lemma_floormod_range": 1,
                      "lemma_mod_unique": 4, "lemma_popc_bits64": 1, "lemma_ctz64": 1, "lemma_ctz64_neg": 1,
                      "lemma_pigeonhole": ("seq", "seq"), "lemma_list_len_fits": ("listvar",)}
    # (a count: every argument an `int`; a tuple: each argument's kind, "seq" a `List[Int]` as its Seq<i64> view,
    # "listvar" a List variable itself)
    # prelude specification functions a Mojo specification may name (name -> the Verus type of each argument, and
    # the result: "int" or "bool"; "seq" is a `List[Int]` passed as its Seq<i64> view)
    PRELUDE_SPECS = {"m2v_bitcount64": (("i64", "nat"), "int"), "m2v_mem": (("seq", "int"), "bool"),
                     "m2v_distinct": (("seq",), "bool")}

    DTYPE_NAMES = {"i64": "int", "u64": "uint", "i8": "int8", "i16": "int16", "i32": "int32", "i128": "int128",
                   "u8": "uint8", "u16": "uint16", "u32": "uint32", "u128": "uint128", "f32": "float32",
                   "f64": "float64", "bool": "bool"}

    def write_value(self, buf: str, x: A.Expr, ctx: Ctx, sp: Span) -> None:
        """Append `x` as Mojo's `write_to` writes it to the String `buf` (a `&mut MString` expression)."""
        if isinstance(x, A.StrLit):
            self.pre_line(ctx, f"mstr_append({buf}, &{self.str_lit(x.value, ctx)[0]});", sp)
            return
        code, t = self.expr(x, ctx)
        tmp = ctx.fresh("wv")
        self.pre_line(ctx, f"let {tmp} = {'' if self.is_copy_type(t) else '&'}{code};", sp)
        self.write_code(buf, tmp, t, ctx, sp)

    def pre_line(self, ctx: Ctx, line: str, sp: Optional[Span]) -> None:
        ctx.pre.append((line, sp))

    def write_code(self, buf: str, code: str, t: RType, ctx: Ctx, sp: Span) -> None:
        """Append the value `code` (a value of a Copy type, or a reference) of type `t` to `buf`."""
        if t.kind in ("string",) and t != WRITER:
            self.pre_line(ctx, f"mstr_append({buf}, {code if code.startswith('&') else '&' + code});", sp)
        elif t.is_int:
            fn = "mstr_from_u128" if t.int_info.rust == "u128" else "mstr_from_i128"
            cast = "" if t.int_info.rust in ("u128", "i128") else " as " + ("u128" if t.int_info.rust == "u128" else "i128")
            self.pre_line(ctx, f"mstr_append({buf}, &{fn}(({code}){cast}));", sp)
        elif t == BOOL:
            tl, fl = self.str_lit("True", ctx)[0], self.str_lit("False", ctx)[0]
            self.pre_line(ctx, f"mstr_append({buf}, &(if {code} {{ {tl} }} else {{ {fl} }}));", sp)
        elif t.kind == "raw" and t.name.endswith("span") and len(t.args) == 1 and t.args[0].is_int:
            self.pre_line(ctx, f"mstr_append({buf}, &m2v_raw_fmt_span::<{t.args[0].rust()}>({code.lstrip('&')}, "
                               f"{self.heap(t.args[0], False, ctx)}));", sp)
        elif t.kind == "codepoint":
            self.pre_line(ctx, f"mstr_append({buf}, &m2v_cp_string({code.lstrip('&')}));", sp)  # the character
        elif t.kind == "tuple":
            # Mojo: "(a, b)", "(a,)" for one element; Strings without quotes
            base = code.lstrip("&")
            lit = lambda x: self.pre_line(ctx, f"mstr_append({buf}, &{self.str_lit(x, ctx)[0]});", sp)  # noqa: E731
            lit("(")
            for k, et in enumerate(t.args):
                if k:
                    lit(", ")
                self.write_code(buf, f"({base}).{k}" if self.is_copy_type(et) else f"&({base}).{k}", et, ctx, sp)
            lit(",)" if len(t.args) == 1 else ")")
        elif t.kind == "dtype":
            name = "m2v_dtype_name"
            if name not in self.simd_fns:
                arms = " ".join(f'{c} => "{r[0]}",' for c, r in enumerate(self.DTYPE_TABLE))
                self.simd_fns[name] = (f"#[verifier::external_body]\nfn {name}(c: u8) -> MString {{\n    let t = match c "
                                       f"{{ {arms} _ => \"invalid\" }};\n    MString {{ bytes: t.as_bytes().to_vec() }}\n}}\n")
            self.pre_line(ctx, f"mstr_append({buf}, &{name}({code.lstrip('&')}));", sp)
        elif t == ERROR:
            self.pre_line(ctx, f"mstr_append({buf}, &mojo_error_string({code if code.startswith('&') else '&' + code}));", sp)
        elif t.kind == "struct" and t.name in self.structs:
            info = self.structs[t.name]
            if "write_to" in info.methods:
                wsig = info.methods["write_to"][0]
                hs = self.heap_args(self.fn_key(replace(wsig, owner=wsig.owner or t.name)) or "", ctx)
                self.pre_line(ctx, f"{code}.write_to({', '.join([buf] + hs)});", sp)
                return
            if "m2v_opaque" in info.decl.decorators:
                raise err(sp, f"writing an opaque {t.name}")
            # the default Writable: `Name[params](field=value, ...)`
            head = info.decl.name
            ps = []
            for mp in info.decl.metaparams:
                v = info.tenv.get(mp.name)
                if isinstance(v, bool):
                    ps.append("True" if v else "False")
                elif isinstance(v, int):
                    kind = mp.kind.name
                    rt = int_type(kind) if kind in INT_TYPES else INT
                    ps.append(f"{v} : SIMD[DType.{self.DTYPE_NAMES[rt.int_info.rust]}, 1]")
                elif isinstance(v, RType) and v.kind != "struct":
                    ps.append(self.reflect_name(v, sp))  # a type parameter, spelled as `reflect[T].name()`
                else:
                    raise err(sp, f"writing {t.name}: its parameter `{mp.name}` (a struct type) is not modeled")
            if ps:
                head += "[" + ", ".join(ps) + "]"
            self.pre_line(ctx, f"mstr_append({buf}, &{self.str_lit(head + '(', ctx)[0]});", sp)
            for k, (fname, ft) in enumerate(info.fields):
                lab = (", " if k else "") + fname + "="
                self.pre_line(ctx, f"mstr_append({buf}, &{self.str_lit(lab, ctx)[0]});", sp)
                base = f"({code})" if code.startswith("&") else code
                fc = f"{base}.{rname(fname)}" if self.is_copy_type(ft) else f"&{base}.{rname(fname)}"
                self.write_code(buf, fc, ft, ctx, sp)
            self.pre_line(ctx, f"mstr_append({buf}, &{self.str_lit(')', ctx)[0]});", sp)
        else:
            name = self.fmt_fn(t, sp)
            self.pre_line(ctx, f"mstr_append({buf}, &{name}({code if code.startswith('&') or self.is_copy_type(t) and t.kind not in ('list', 'optional') else '&' + code}));", sp)

    def fmt_fn(self, t: RType, sp: Span) -> str:
        """A generated (external) function formatting a List / SIMD / Optional / float value as Mojo writes it."""
        name = "m2v_fmt_" + re.sub(r"[^A-Za-z0-9]", "_", t.rust())
        if name not in self.simd_fns:
            body = self.rust_writer(t, "x", sp, sink="s")
            arg = f"x: &{t.rust()}" if not self.is_copy_type(t) or t.kind in ("list", "optional") else f"x: {t.rust()}"
            pre = "" if arg.startswith("x: &") else "let x = &x; "
            self.simd_fns[name] = (f"#[verifier::external_body]\nfn {name}({arg}) -> MString {{\n    {pre}let mut s = "
                                   f"std::string::String::new();\n    {body}\n    MString {{ bytes: s.into_bytes() }}\n}}\n")
        return name

    def rust_writer(self, t: RType, x: str, sp: Span, depth: int = 0, sink: str = "") -> str:
        """Rust (outside the model) that prints `x: &T` as Mojo's `write_to` does (or appends it to the String `sink`);
        Lists and SIMD vectors print `[a, b]` with each element's own writer (strings unquoted)."""
        out = (lambda fmt, *a: f'{{ use std::fmt::Write; write!({sink}, {fmt}{"".join(", " + v for v in a)}).unwrap(); }}') \
            if sink else (lambda fmt, *a: f'print!({fmt}{"".join(", " + v for v in a)});')
        if t.is_int:
            return out('"{}"', x)
        if t == BOOL:
            return out('"{}"', f'if *{x} {{ "True" }} else {{ "False" }}')
        if t.kind == "string":
            return out('"{}"', f"std::string::String::from_utf8_lossy(&{x}.bytes)")
        if t.kind == "float":
            return out('"{}"', f"mojo_float_repr(format!(\"{{:e}}\", *{x}), {x}.is_nan(), {x}.is_infinite(), {x}.is_sign_negative())")
        if t.kind in ("list", "simd"):
            i, y = f"i{depth}", f"y{depth}"
            inner = self.rust_writer(t.args[0], y, sp, depth + 1, sink)
            return (f'{out(chr(34) + "[" + chr(34))} for ({i}, {y}) in {x}.iter().enumerate() {{ if {i} > 0 {{ '
                    f'{out(chr(34) + ", " + chr(34))} }} {inner} }} {out(chr(34) + "]" + chr(34))}')
        if t.kind == "optional":
            y = f"y{depth}"
            inner = self.rust_writer(t.args[0], y, sp, depth + 1, sink)
            return f'match {x} {{ Some({y}) => {{ {inner} }}, None => {{ {out(chr(34) + "None" + chr(34))} }} }}'
        raise err(sp, f"print() of {t}")

    def list_printer(self, t: RType, sp: Span) -> str:
        """The name of a generated (external) function printing a List of `t`'s element type."""
        name = "m2v_print_" + re.sub(r"[^A-Za-z0-9]", "_", t.rust())
        if name not in self.simd_fns:
            body = self.rust_writer(t, "x", sp)
            self.simd_fns[name] = (f"#[verifier::external_body]\nfn {name}(x: &{t.rust()}) {{\n    {body}\n}}\n")
        return name

    def if_stmt(self, s: A.If, ctx: Ctx) -> None:
        self.line(f"if {self.cond(s.test, ctx)} {{", s.span)
        self.indent += 1
        self.block(s.body, ctx)
        self.indent -= 1
        if s.orelse:
            self.line("} else {")
            self.indent += 1
            self.block(s.orelse, ctx)
            self.indent -= 1
        self.line("}")
