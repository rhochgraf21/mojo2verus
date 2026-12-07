"""Convert the mblack concrete syntax tree into the translator AST (`ast.py`).

Anything outside the supported subset raises `Unsupported` with the Mojo span, following
the plan's rule: if unsure, reject.
"""

from __future__ import annotations

from dataclasses import replace
from typing import Optional, Union

from . import ast as A
from .parse import Leaf, MojoSyntaxError, NL, Node, Span, parse_source, span_of, type_name


class Unsupported(MojoSyntaxError):
    pass


# DType's members (std/builtin/dtype.mojo, Mojo 1.2.0): what an implicit member reference `.name` can denote in
# expressions
DTYPE_MEMBERS = {
    "bool", "int", "uint", "uint8", "int8", "uint16", "int16", "uint32", "int32", "uint64", "int64", "uint128",
    "int128", "uint256", "int256", "float4_e2m1fn", "float6_e2m3fn", "float6_e3m2fn", "float8_e8m0fnu",
    "float8_e3m4", "float8_e4m3fn", "float8_e4m3fnuz", "float8_e5m2", "float8_e5m2fnuz", "bfloat16", "float16",
    "float32", "float64",
}


# Spec decorators consumed by spec extraction (§2 of the plan).
SPEC_DECORATORS = {
    "requires", "ensures", "ensures_err", "raises_if", "decreases", "recommends", "modifies",
    "spec", "proof", "opaque", "rlimit", "nonlinear", "trusted", "partial", "wrapping", "wf_free_loops",
    "verify", "wf", "measure", "invariant", "ghost",
}
# In-body spec statements; `invariant`/`loop_ensures`/`decreases` only as leading loop statements.
LOOP_SPEC_CALLS = {"invariant", "loop_ensures", "decreases"}
BODY_SPEC_CALLS = {"prove", "assume", "use_lemma", "reveal", "reveal_with_fuel"}
SPEC_NAMES = SPEC_DECORATORS | LOOP_SPEC_CALLS | BODY_SPEC_CALLS | {"ghost"}

# Decorators the translator understands and that have no verification meaning.
# Mojo 1.2 built-ins (docs/site/reference/decorators/index.mdx) plus stdlib-internal ones.
IGNORED_DECORATORS = {"always_inline", "no_inline", "doc_hidden", "deprecated", "inline", "stable",
                      "align", "unavailable", "__allow_legacy_custom_self_type", "__parameter"}
KNOWN_DECORATORS = IGNORED_DECORATORS | {"fieldwise_init", "staticmethod", "implicit"}

COMPARISON_OPS = {"<", "<=", ">", ">=", "==", "!=", "in", "not in", "is", "is not"}


class Builder:
    def __init__(self, filename: str):
        self.file = filename
        self.local_imports: list[A.Import] = []

    # ------------------------------------------------------------ helpers

    def sp(self, n: NL) -> Span:
        return span_of(n, self.file)

    def unsupported(self, n: NL, what: str) -> Unsupported:
        return Unsupported(self.sp(n), f"unsupported: {what}")

    @staticmethod
    def sig(n: NL) -> list[NL]:
        """Children without indentation/newline/empty tokens."""
        return [c for c in n.children if not (isinstance(c, Leaf) and type_name(c) in
                                                 ("NEWLINE", "INDENT", "DEDENT", "ENDMARKER"))]

    # ------------------------------------------------------------ module

    def module(self, root: NL) -> A.Module:
        decls: list[A.Decl] = []
        for c in self.sig(root):
            decls.extend(self.top(c))
        # an import inside a function binds its names module-wide here: sound, because an imported name that the
        # translator does not model is rejected at every use (emit.Emitter.check_import)
        return A.Module(self.file, list(self.local_imports) + decls)

    def top(self, n: NL) -> list[A.Decl]:
        t = type_name(n)
        if t == "decorated":
            decos, target = self.decorators(n)
            return [self.decorated_target(target, decos)]
        if t == "funcdef":
            return [self.funcdef(n, [])]
        if t == "async_stmt" and type_name(n.children[1]) == "funcdef":
            return [self.async_funcdef(n.children[1], [])]
        if t == "classdef":
            if n.children[0].value == "trait":
                return [self.traitdef(n)]
            return [self.structdef(n, [])]
        if t == "simple_stmt":
            out: list[A.Decl] = []
            for s in self.sig(n):
                if type_name(s) in ("import_name", "import_from"):
                    out.append(self.import_(s))
                elif type_name(s) == "comptime_stmt":
                    out.append(self.module_comptime(s))
                elif type_name(s) == "STRING" or (type_name(s) == "atom" and all(type_name(c) == "STRING"
                                                                                  for c in s.children)):
                    pass  # a docstring (of the module or of the declaration above): no effect
                else:
                    raise self.unsupported(s, "module-level statement (only defs, structs, imports, comptime)")
            return out
        if t == "comptime_stmt":
            return [self.module_comptime(n)]
        raise self.unsupported(n, f"module-level `{t}`")

    def module_comptime(self, n: NL) -> A.Decl:
        """`comptime f = lambda (x: T) -> R: e` is the function it denotes; other comptime values are declarations."""
        cd = self.comptime(n)
        fn = self.lambda_function(cd.name, cd.value, static=False) if cd.value is not None and cd.type is None \
            else None
        if fn is not None and cd.params:
            fn.metaparams = list(cd.params) + fn.metaparams  # `comptime ADD_GEN[N: Int] = lambda ...`
        return fn if fn is not None else cd

    def import_(self, n: NL) -> A.Import:
        t = type_name(n)
        if t == "import_name":
            target = n.children[1]
            if type_name(target) == "dotted_as_name":  # import a.b as c
                return A.Import(self.dotted(target.children[0]), [], self.sp(n), target.children[2].value)
            if type_name(target) == "dotted_as_names":
                raise self.unsupported(n, "several modules in one `import`")
            mod = self.dotted(target)
            return A.Import(mod, [], self.sp(n))
        # from X import a as b, c
        ch = n.children
        mod = self.dotted(ch[1])
        names_node = ch[3]
        if isinstance(names_node, Leaf) and names_node.value == "(":
            names_node = ch[4]
        names: list[tuple[str, Optional[str]]] = []
        items = [names_node] if type_name(names_node) != "import_as_names" else [
            c for c in names_node.children if not (isinstance(c, Leaf) and c.value == ",")]
        for it in items:
            if type_name(it) == "import_as_name":
                names.append((it.children[0].value, it.children[2].value))
            elif isinstance(it, Leaf) and it.value == "*":
                names.append(("*", None))
            else:
                names.append((it.value, None))
        return A.Import(mod, names, self.sp(n))

    def dotted(self, n: NL) -> str:
        return "".join(l.value for l in n.leaves())

    def comptime(self, n: NL) -> A.ComptimeDecl:
        body = [c for c in n.children if type_name(c) == "alias_stmt_body"]
        if not body:
            raise self.unsupported(n, "comptime block form")
        ch = body[0].children
        name = ch[0].value
        if len(ch) >= 4 and type_name(ch[1]) == "metaparams":
            # `comptime AddOne[a: Int]: Int = a + 1`, `comptime Sq[n: Int] = Matrix[n, n]`: a parametric alias
            mps = self.metaparams(ch[1])
            rest = [ch[0]] + [c for c in ch[2:] if type_name(c) != "where_clause"]
            wheres = [self.expr(c.children[1]) for c in ch[2:] if type_name(c) == "where_clause"]
            if wheres and len(rest) in (3, 5):
                # `comptime Mid[lo: Int, hi: Int]: Int where lo < hi = ...`: the value, valid only where the
                # condition holds (checked when an instance is evaluated)
                k = len(rest) - 1
                rest[k] = None  # (replaced below)
                val = self.expr([c for c in ch[2:] if type_name(c) != "where_clause"][-1])
                sp_ = self.sp(n)
                guarded = A.Call(sp_, A.Name(sp_, "m2v_comptime_where"), [wheres[0], val], [])
                ty = self.typeref(rest[2]) if len(rest) == 5 else None
                return A.ComptimeDecl(name, ty, guarded, sp_, mps)
            if len(rest) == 3 and rest[1].value == "=":
                return A.ComptimeDecl(name, None, self.expr(rest[2]), self.sp(n), mps)
            if len(rest) == 5 and rest[1].value == ":" and rest[3].value == "=":
                return A.ComptimeDecl(name, self.typeref(rest[2]), self.expr(rest[4]), self.sp(n), mps)
            raise self.unsupported(n, "parametric comptime declaration form")
        if len(ch) == 3 and ch[1].value == ":":
            return A.ComptimeDecl(name, self.typeref(ch[2]), None, self.sp(n))  # trait requirement
        if len(ch) == 3:
            return A.ComptimeDecl(name, None, self.expr(ch[2]), self.sp(n))
        if len(ch) == 5 and ch[1].value == ":":
            return A.ComptimeDecl(name, self.typeref(ch[2]), self.expr(ch[4]), self.sp(n))
        raise self.unsupported(n, "comptime declaration form")

    # ------------------------------------------------------------ decorators

    def decorators(self, n: NL) -> tuple[list[NL], NL]:
        d, target = n.children[0], n.children[1]
        decos = [d] if type_name(d) == "decorator" else [c for c in d.children if type_name(c) == "decorator"]
        return decos, target

    def deco_parts(self, d: NL) -> tuple[str, Optional[A.Call], NL]:
        """Return (name, call-or-None, node) for one decorator."""
        body = d.children[1]
        if isinstance(body, Leaf):
            return body.value, None, d
        e = self.expr(body)
        if isinstance(e, A.Call) and isinstance(e.func, A.Name):
            return e.func.id, e, d
        if isinstance(e, A.Name):
            return e.id, None, d
        return self.dotted(body), None, d

    def decorated_target(self, target: NL, decos: list[NL]) -> A.Decl:
        t = type_name(target)
        if t == "funcdef":
            return self.funcdef(target, decos)
        if t == "async_funcdef":
            return self.async_funcdef(target.children[1], decos)
        ignorable = all(self.deco_parts(d)[0] in IGNORED_DECORATORS for d in decos)
        if t == "classdef" and target.children[0].value == "trait" and ignorable:
            return self.traitdef(target)  # `@deprecated` / `@doc_hidden` trait: no verification meaning
        if t == "classdef":
            return self.structdef(target, decos)
        if t == "comptime_stmt" and ignorable:
            return self.module_comptime(target)
        raise self.unsupported(target, f"decorated `{t}`")

    def async_funcdef(self, n: NL, decos: list[NL], in_struct: bool = False) -> A.FuncDef:
        f = self.funcdef(n, decos, in_struct=in_struct)
        f.is_async = True
        return f

    def func_specs(self, decos: list[NL]) -> tuple[A.FuncSpecs, list[str]]:
        specs = A.FuncSpecs()
        others: list[str] = []
        for d in decos:
            name, call, node = self.deco_parts(d)
            args = call.args if call else []
            if name in ("requires", "ensures", "ensures_err", "raises_if", "decreases", "recommends", "modifies"):
                if not args:
                    raise Unsupported(self.sp(node), f"@{name} needs at least one argument")
                getattr(specs, name).extend(args)
            elif name == "invariant":
                if not args:
                    raise Unsupported(self.sp(node), "@invariant needs at least one argument")
                specs.invariants.extend(args)
            elif name in ("spec", "proof"):
                specs.mode = name
            elif name in ("opaque", "nonlinear", "trusted", "partial", "wrapping", "wf_free_loops"):
                specs.flags.add(name)
            elif name == "rlimit":
                if len(args) == 1 and isinstance(args[0], A.Name) and args[0].id == "infinity":
                    specs.rlimit = "infinity"  # type: ignore[assignment]
                elif len(args) != 1 or not isinstance(args[0], A.IntLit):
                    raise Unsupported(self.sp(node), "@rlimit takes one integer literal or `infinity`")
                else:
                    specs.rlimit = args[0].value
            elif name in ("verify", "wf", "measure"):
                raise Unsupported(self.sp(node), f"@{name} is not valid on a function")
            elif name in KNOWN_DECORATORS:
                others.append(name)
            else:
                raise Unsupported(self.sp(node), f"unknown decorator @{name}")
        return specs, others

    # ------------------------------------------------------------ functions

    def funcdef(self, n: NL, decos: list[NL], in_struct: bool = False) -> A.FuncDef:
        ch = n.children
        if ch[0].value != "def":
            raise self.unsupported(n, f"`{ch[0].value}` function (Mojo 1.2 only has `def`)")
        name = ch[1].value
        i = 2
        metaparams: list[A.MetaParam] = []
        if type_name(ch[i]) == "metaparams":
            metaparams = self.metaparams(ch[i])
            i += 1
        params_node = ch[i]
        i += 1
        raises = False
        raises_type = None
        ret_ref = False
        ret = None
        captures = None
        where: list[A.Expr] = []
        while i < len(ch) and not (isinstance(ch[i], Leaf) and ch[i].value == ":"):
            c = ch[i]
            if type_name(c) == "captures":
                captures = self.captures(c)
            elif type_name(c) == "where_clause":
                where.append(self.expr(c.children[1]))  # `where cond [else "message"]`: the message is Mojo's
            elif isinstance(c, Leaf) and c.value == "where":
                raise self.unsupported(c, "`where` clause form")
            elif type_name(c) == "global_effect_keyword":
                kws = c.children
                if kws[0].value != "raises" or len(kws) != 2:
                    raise self.unsupported(c, "function effect")
                raises = True
                raises_type = self.typeref(kws[1])
            elif isinstance(c, Leaf) and c.value == "raises":
                raises = True
                if i + 1 < len(ch) and not (isinstance(ch[i + 1], Leaf) and ch[i + 1].value in ("->", ":")) \
                        and type_name(ch[i + 1]) not in ("captures", "where_clause"):
                    raises_type = self.typeref(ch[i + 1])
                    i += 1
            elif isinstance(c, Leaf) and c.value == "->":
                rn = ch[i + 1]
                if type_name(rn) == "result_type" and isinstance(rn.children[0], Leaf) and rn.children[0].value == "ref":
                    ret, ret_ref = self.typeref(rn.children[-1]), True  # `-> ref[origin] T` (the origin is checked by Mojo)
                else:
                    ret = self.typeref(rn)
                i += 1
            elif isinstance(c, Leaf) and c.value in ("capturing", "escaping"):
                raise self.unsupported(c, f"`{c.value}` effect (phase 3)")
            else:
                raise self.unsupported(c, "function signature element")
            i += 1
        body_node = ch[i + 1]
        specs, others = self.func_specs(decos)
        if ret is not None and ret.name == "None" and not ret.args:
            ret = None  # `-> None`: no result
        elif ret is not None and ret.name == "Never" and not ret.args:
            # `-> Never`: the function never returns normally (it raises, aborts or loops): no result, and a
            # normal return is a verification error
            ret = None
            specs.ensures.append(A.BoolLit(self.sp(n), False))
            others = list(others) + ["m2v_never"]  # a call statement to it ends the caller's path (emit)
        if raises_type is not None and raises_type.name == "Never" and not raises_type.args:
            raises, raises_type = False, None  # `raises Never`: does not raise
        self._self_type = None
        params, self_conv, is_static = self.params(params_node, in_struct, others)
        for p in params:
            if p.kind == "pack" and p.type.args and p.type.args[0].name == "SomeTypeList" \
                    and len(p.type.args[0].args) == 1:
                # `*pack: *SomeTypeList[Writable]`: an implicit variadic type parameter
                g = f"m2v_some_pack_{p.name}"
                metaparams.append(A.MetaParam(g, p.type.args[0].args[0], None, p.span, infer_only=True, variadic=True))
                p.type = A.TypeRef("*", [A.TypeRef(g, [], p.span)], p.span)
        for p in params:
            if p.kind == "variadic" and p.convention == "mut":
                # a pack cannot change size: the caller writes each element back by index (emit:
                # `mut_variadic_call`), so the body must keep the length
                sp_ = p.span
                ln = lambda x: A.Call(sp_, A.Name(sp_, "len"), [x], [])
                specs.ensures.append(A.Compare(sp_, ln(A.Name(sp_, p.name)), ["=="],
                                               [ln(A.Call(sp_, A.Name(sp_, "old"), [A.Name(sp_, p.name)], []))]))
        fn_kinds = {mp.name: mp for mp in metaparams if mp.kind.name == "def"}
        if not in_struct and any(p.type is not None and (p.type.name == "def" or (p.type.name in fn_kinds
                                                                                   and not p.type.args))
                                 for p in params):
            # a function-typed argument (`action: def() thin -> Int`): a compile-time parameter, so the function
            # is instantiated per function value passed (as for `[f: def(...)]`); calls pass it positionally
            keep = []
            for k, p in enumerate(params):
                if p.type is not None and p.type.name in fn_kinds and not p.type.args and p.convention == "read" \
                        and p.default is None and p.kind == "normal":
                    # `greet: G` with `G: def(String) -> None`: the argument binds G's function
                    g = fn_kinds[p.type.name]
                    metaparams.remove(g)
                    metaparams.append(A.MetaParam(p.name, g.kind, None, p.span, arg_index=k))
                    del fn_kinds[p.type.name]
                elif p.type is not None and p.type.name == "def" and p.convention == "read" and p.default is None \
                        and p.kind == "normal":
                    metaparams.append(A.MetaParam(p.name, p.type, None, p.span, arg_index=k))
                else:
                    keep.append(p)
            params = keep
        body = self.suite(body_node)
        required = len(body) == 1 and isinstance(body[0], A.ExprStmt) and isinstance(body[0].value, A.Ellipsis_)
        if required:
            body = []
        return A.FuncDef(name, params, ret, raises, raises_type, body, specs, others, self.sp(n),
                         self_convention=self_conv, is_static=is_static, metaparams=metaparams,
                         captures=captures, required=required, where=where, ret_ref=ret_ref,
                         self_type=self._self_type)

    def metaparams(self, n: NL) -> list[A.MetaParam]:
        inner = n.children[1]
        items = list(inner.children) if type_name(inner) == "typedargslist" else [inner]
        out: list[A.MetaParam] = []
        expect_default = False
        star = False
        for it in items:
            if isinstance(it, Leaf) and it.value == ",":
                star = False  # a bare `*,`: the keyword-only marker (Mojo checks how they are passed)
                continue
            if isinstance(it, Leaf) and it.value == "=":
                expect_default = True
                continue
            if isinstance(it, Leaf) and it.value == "//":
                if any(m.infer_only for m in out):
                    raise self.unsupported(it, "two `//` markers")
                for m in out:
                    m.infer_only = True  # the parameters so far are infer-only
                continue
            if isinstance(it, Leaf) and it.value == "/":
                continue  # positional-only marker (Mojo checks how they are passed)
            if isinstance(it, Leaf) and it.value == "*":
                star = True
                continue
            if expect_default:
                out[-1].default = self.expr(it)
                expect_default = False
                continue
            if type_name(it) != "tname":
                raise self.unsupported(it, "compile-time parameter (needs `name: Kind`)")
            out.append(A.MetaParam(it.children[0].value, self.typeref(it.children[2]), None, self.sp(it),
                                   variadic=star))
            star = False
        return out

    def captures(self, n: NL) -> list[tuple[str, str]]:
        """`{k, mut t, var x^}` capture lists of nested functions and lambdas."""
        out: list[tuple[str, str]] = []
        inner = [c for c in n.children if not (isinstance(c, Leaf) and c.value in "{}")]
        if not inner:
            return out
        node = inner[0]
        items = list(node.children) if type_name(node) == "capture_list" else [node]
        # ("read" | "mut" | "var" | "move", name); the name "*" is the default for every other free variable
        for it in items:
            if isinstance(it, Leaf) and it.value == ",":
                continue
            if isinstance(it, Leaf) and it.value in ("imm", "mut", "var"):
                out.append(({"imm": "read"}.get(it.value, it.value), "*"))  # `{mut}`: the default convention
            elif isinstance(it, Leaf) and type_name(it) == "NAME":
                out.append(("read", it.value))
            elif type_name(it) == "capture_item" and all(isinstance(c, Leaf) for c in it.children):
                toks = [c.value for c in it.children]
                kw = {"imm": "read", "mut": "mut", "var": "var", "ref": "ref"}
                if len(toks) == 2 and toks[0] in kw and toks[1] != "^":
                    out.append((kw[toks[0]], toks[1]))  # `mut t`
                elif toks == ["var", "^"]:
                    out.append(("move", "*"))  # `{var^}`: every free variable is transferred
                elif len(toks) == 3 and toks[0] == "var" and "^" in toks[1:]:
                    out.append(("move", toks[2] if toks[1] == "^" else toks[1]))  # `var x^`: transferred
                elif len(toks) == 2 and toks[1] == "^" and toks[0] not in kw:
                    out.append(("move", toks[0]))  # `x^`
                else:
                    raise self.unsupported(it, "capture list entry")
            else:
                raise self.unsupported(it, "capture list entry")
        return out

    def params(self, n: NL, in_struct: bool, decos: list[str]) -> tuple[list[A.Param], Optional[str], bool]:
        inner = [c for c in n.children if not (isinstance(c, Leaf) and c.value in "()")]
        items: list[NL] = []
        if inner:
            node = inner[0]
            items = list(node.children) if type_name(node) == "typedargslist" else [node]
        params: list[A.Param] = []
        conv = "read"
        default_for: Optional[A.Param] = None
        expect_default = False
        kwonly = False
        star = False  # a `*` just seen: `*name: T` is a variadic parameter, a bare `*,` the keyword-only marker
        for it in items:
            if isinstance(it, Leaf):
                v = it.value
                if v == ",":
                    conv = "read"
                    if star:
                        star, kwonly = False, True
                    continue
                if v in ("mut", "var", "out", "ref", "deinit", "imm", "read", "owned", "inout", "borrowed"):
                    if v in ("read", "owned", "inout", "borrowed"):
                        raise self.unsupported(it, f"convention `{v}` was removed from Mojo (use imm/mut/var)")
                    conv = "read" if v == "imm" else v
                    continue
                if v == "=":
                    expect_default = True
                    continue
                if v == "/":
                    for p in params:
                        p.kind = "posonly"
                    continue
                if v == "*":
                    star = True
                    continue
                if v == "**":
                    star = "kw"  # `**kwargs: T`: the keyword arguments no other parameter takes
                    continue
                if type_name(it) == "NAME":
                    if expect_default:
                        assert default_for is not None
                        default_for.default = A.BoolLit(self.sp(it), v == "True") if v in ("True", "False") \
                            else A.NoneLit(self.sp(it)) if v == "None" else A.Name(self.sp(it), v)
                        expect_default = False
                        continue
                    p = A.Param(v, conv, None, None, self.sp(it), "kwonly" if kwonly else "normal")
                    params.append(p)
                    default_for = p
                    continue
                if expect_default:
                    assert default_for is not None
                    default_for.default = self.expr(it)
                    expect_default = False
                    continue
                raise self.unsupported(it, "parameter")
            t = type_name(it)
            if expect_default:
                assert default_for is not None
                default_for.default = self.expr(it)
                expect_default = False
                continue
            if t == "convention" and isinstance(it.children[0], Leaf) and it.children[0].value in ("ref", "mut"):
                conv = it.children[0].value  # `ref[origin] x: T`: the origin is the caller's (bound by inference)
                continue
            if t == "tname":
                pname = it.children[0].value
                ptype = self.typeref(it.children[2])
                if star == "kw":
                    if conv not in ("read", "var"):
                        raise self.unsupported(it, f"`{conv}` keyword-variadic parameter")
                    params.append(A.Param(pname, conv, ptype, None, self.sp(it), "kwvariadic"))
                    star = False
                    continue
                if star:
                    # `*values: T`: the remaining positional arguments; parameters after it are keyword-only
                    if conv not in ("read", "mut", "var"):
                        raise self.unsupported(it, f"`{conv}` variadic parameter")
                    p = A.Param(pname, conv, ptype, None, self.sp(it), "pack" if ptype.name == "*" else "variadic")
                    star, kwonly = False, True
                else:
                    p = A.Param(pname, conv, ptype, None, self.sp(it), "kwonly" if kwonly else "normal")
                params.append(p)
                default_for = p
            elif t in ("tname_star", "star_expr"):
                raise self.unsupported(it, "variadic parameters (phase 2)")
            else:
                raise self.unsupported(it, f"parameter form `{t}`")
        self_conv = None
        is_static = "staticmethod" in decos
        if in_struct and not is_static:
            if not params or params[0].name != "self":
                raise Unsupported(params[0].span if params else self.sp(n), "method without `self`")
            self_conv = params[0].convention
            self._self_type = params[0].type
            params = params[1:]
        return params, self_conv, is_static

    @staticmethod
    def lambda_function(name: str, v: A.Expr, static: bool) -> Optional[A.FuncDef]:
        """A comptime member bound to a typed lambda without captures, as the function it denotes."""
        if not (isinstance(v, A.Lambda) and v.typed and not v.captures and v.ret is not None
                and all(t is not None for _, t in v.params)):
            return None
        sp = v.span
        convs = v.convs or ["read"] * len(v.params)
        params = [A.Param(n, c, t, None, sp) for (n, t), c in zip(v.params, convs)]
        return A.FuncDef(name, params, v.ret, v.raises, None, [A.Return(sp, v.body)], A.FuncSpecs(), [], sp,
                         is_static=static, metaparams=list(v.metaparams))  # (`lambda [N: Int](x: Int) ...`)

    # ------------------------------------------------------------ structs

    def structdef(self, n: NL, decos: list[NL]) -> A.StructDef:
        ch = n.children
        if ch[0].value != "struct":
            raise self.unsupported(n, f"`{ch[0].value}` (only `struct` is supported)")
        name = ch[1].value
        traits: list[A.TypeRef] = []
        trait_where: dict[str, A.Expr] = {}
        i = 2
        metaparams: list[A.MetaParam] = []
        if type_name(ch[i]) == "metaparams":
            metaparams = self.metaparams(ch[i])
            i += 1
        if isinstance(ch[i], Leaf) and ch[i].value == "(":
            if not (isinstance(ch[i + 1], Leaf) and ch[i + 1].value == ")"):
                arg = ch[i + 1]
                parts = [c for c in arg.children if not (isinstance(c, Leaf) and c.value == ",")] \
                    if type_name(arg) == "arglist" else [arg]
                for p in parts:
                    if type_name(p) == "argument" and len(p.children) == 2 \
                            and type_name(p.children[1]) == "where_clause":
                        # conditional conformance: the struct conforms only in instantiations where it holds
                        tr = self.typeref(p.children[0])
                        trait_where[tr.name] = self.expr(p.children[1].children[1])
                        traits.append(tr)
                    elif type_name(p) == "not_test" and isinstance(p.children[1], Leaf):
                        traits.append(A.TypeRef("not " + p.children[1].value, [], self.sp(p)))
                    elif type_name(p) == "argument" and len(p.children) == 3 and type_name(p.children[0]) == "not_test" \
                            and isinstance(p.children[1], Leaf) and p.children[1].value == "else" \
                            and isinstance(p.children[0].children[1], Leaf):
                        # `not Deinitable else "call 'release()'"`: an opt-out (the message is Mojo's diagnostic)
                        traits.append(A.TypeRef("not " + p.children[0].children[1].value, [], self.sp(p)))
                    else:
                        traits.append(self.typeref(p))
                i += 3
            else:
                i += 2
        body = ch[i + 1]
        deco_names: list[str] = []
        wf: list[A.Expr] = []
        measure: Optional[A.Expr] = None
        for d in decos:
            dname, call, node = self.deco_parts(d)
            if dname == "wf":
                if not call or len(call.args) != 1:
                    raise Unsupported(self.sp(node), "@wf takes one expression")
                wf.append(call.args[0])
            elif dname == "measure":
                if not call or len(call.args) != 1 or measure is not None:
                    raise Unsupported(self.sp(node), "@measure takes one expression (once per struct)")
                measure = call.args[0]
            elif dname == "align" and call is not None and len(call.args) == 1 and isinstance(call.args[0], A.IntLit):
                deco_names.append(f"align={call.args[0].value}")  # `@align(n)`: a minimum alignment (size_of/align_of)
            elif dname == "fieldwise_init" or dname in IGNORED_DECORATORS or dname in ("ghost", "explicit_destroy"):
                deco_names.append(dname)  # `@ghost` token types (Phase 5c); `@explicit_destroy` makes them linear
            else:
                raise Unsupported(self.sp(node), f"unsupported struct decorator @{dname}")
        param_comptimes: dict[str, tuple[list[A.MetaParam], A.Expr]] = {}
        fields: list[A.FieldDecl] = []
        methods: list[A.FuncDef] = []
        comptimes: list[tuple[str, A.Expr]] = []
        for s in self.sig(body):
            t = type_name(s)
            if t == "comptime_stmt":
                cd = self.comptime(s)
                if cd.value is None:
                    raise self.unsupported(s, "struct comptime member without a value")
                fn = self.lambda_function(cd.name, cd.value, static=True)
                if fn is not None:
                    methods.append(fn)  # `comptime f = lambda (x: T) -> R: e`: a static method
                    continue
                if cd.params:
                    param_comptimes[cd.name] = (cd.params, cd.value)
                    continue
                comptimes.append((cd.name, cd.value))
                continue
            if t == "decorated":
                ds0, target0 = self.decorators(s)
                if type_name(target0) == "var_stmt" and all(self.deco_parts(d)[0] == "doc_hidden" for d in ds0) \
                        and type_name(target0.children[1]) == "top_expr_stmt":
                    # `@doc_hidden var f: T`: documentation only
                    te = target0.children[1].children
                    if len(te) == 2 and type_name(te[1]) == "annassign" and len(te[1].children) == 2:
                        fields.append(A.FieldDecl(te[0].value, self.typeref(te[1].children[1]), self.sp(target0)))
                        continue
            if t == "funcdef":
                methods.append(self.funcdef(s, [], in_struct=True))
            elif t == "async_stmt" and type_name(s.children[1]) == "funcdef":
                methods.append(self.async_funcdef(s.children[1], [], in_struct=True))
            elif t == "decorated":
                ds, target = self.decorators(s)
                if type_name(target) == "async_funcdef":
                    methods.append(self.async_funcdef(target.children[1], ds, in_struct=True))
                    continue
                if type_name(target) != "funcdef":
                    raise self.unsupported(target, "decorated struct member")
                methods.append(self.funcdef(target, ds, in_struct=True))
            elif t == "simple_stmt":
                for st in self.sig(s):
                    if type_name(st) == "expr_stmt" and type_name(st.children[0]) == "expr" \
                            and st.children[0].children[0].value == "var":
                        fname = st.children[0].children[1].value
                        ann = st.children[1]
                        if type_name(ann) != "annassign" or len(ann.children) != 2:
                            raise self.unsupported(st, "field declaration must be `var name: Type`")
                        fields.append(A.FieldDecl(fname, self.typeref(ann.children[1]), self.sp(st)))
                    elif type_name(st) == "STRING":
                        continue  # docstring
                    elif isinstance(st, Leaf) and st.value in ("pass", "..."):
                        continue  # (`...`: an empty body, as `pass`)
                    elif type_name(st) == "atom" and "".join(lf.value for lf in st.leaves()) == "...":
                        continue
                    else:
                        raise self.unsupported(st, "struct member (fields and methods only)")
            else:
                raise self.unsupported(s, f"struct member `{t}`")
        return A.StructDef(name, traits, fields, methods, deco_names, wf, self.sp(n), metaparams, comptimes, measure,
                           trait_where, param_comptimes)

    def traitdef(self, n: NL) -> A.TraitDef:
        ch = n.children
        name = ch[1].value
        parents: list[A.TypeRef] = []
        i = 2
        if type_name(ch[i]) == "metaparams":
            raise self.unsupported(ch[i], "parametric traits")
        if isinstance(ch[i], Leaf) and ch[i].value == "(":
            if not (isinstance(ch[i + 1], Leaf) and ch[i + 1].value == ")"):
                arg = ch[i + 1]
                parts = [c for c in arg.children if not (isinstance(c, Leaf) and c.value == ",")] \
                    if type_name(arg) == "arglist" else [arg]
                parents = [self.typeref(p) for p in parts]
                i += 3
            else:
                i += 2
        body = ch[i + 1]
        methods: list[A.FuncDef] = []
        comptimes: list[A.ComptimeDecl] = []
        for s in self.sig(body):
            t = type_name(s)
            if t == "comptime_stmt":
                comptimes.append(self.comptime(s))
            elif t == "funcdef":
                methods.append(self.funcdef(s, [], in_struct=True))
            elif t == "decorated":
                ds, target = self.decorators(s)
                if type_name(target) != "funcdef":
                    raise self.unsupported(target, "decorated trait member")
                methods.append(self.funcdef(target, ds, in_struct=True))
            elif t == "simple_stmt" and all(type_name(x) == "STRING" or (isinstance(x, Leaf) and x.value == "pass")
                                            for x in self.sig(s)):
                continue
            else:
                raise self.unsupported(s, "trait member (methods and comptime members only)")
        return A.TraitDef(name, parents, methods, self.sp(n), comptimes)

    # ------------------------------------------------------------ types

    def typeref(self, n: NL) -> A.TypeRef:
        if isinstance(n, Leaf):
            if type_name(n) == "NAME":
                return A.TypeRef(n.value, [], self.sp(n))
            raise self.unsupported(n, "type expression")
        t = type_name(n)
        if t == "typeconv" and len(n.children) == 2 and isinstance(n.children[0], Leaf) \
                and n.children[0].value in ("var", "mut", "read", "ref", "deinit", "out"):
            return self.typeref(n.children[1])  # `def(var T)`: the convention is the function's own
        if t == "typeconv" and len(n.children) == 3 and isinstance(n.children[1], Leaf) and n.children[1].value == ":":
            return self.typeref(n.children[2])  # `def(x: Int)`: a named parameter of a function type
        if t == "typeconv" and len(n.children) == 4 and isinstance(n.children[0], Leaf) \
                and n.children[0].value in ("*", "**") and n.children[2].value == ":":
            # `def(*args: Int)`: a variadic parameter of a function type
            return A.TypeRef("*" if n.children[0].value == "*" else "**", [self.typeref(n.children[3])], self.sp(n))
        if t == "typeconvexpr":
            t = "power"  # `def(Scalar[dt], ...)`: a parameter type with trailers
        if t in ("power", "type_power"):
            base = n.children[0]
            if not isinstance(base, Leaf):
                raise self.unsupported(n, "type expression")
            name = base.value
            args: list[A.TypeRef] = []
            margs: list[A.TypeRef] = []
            dotted_after_args = False
            for tr in n.children[1:]:
                if type_name(tr) == "trailer" and tr.children[0].value == ".":
                    name = f"{name}.{tr.children[1].value}"
                    dotted_after_args = bool(args)
                elif type_name(tr) == "trailer" and tr.children[0].value == "[":
                    inner = tr.children[1]
                    parts = [c for c in inner.children if not (isinstance(c, Leaf) and c.value == ",")] \
                        if type_name(inner) in ("subscriptlist", "arglist") else [inner]
                    if dotted_after_args:
                        margs = [self.type_arg(p) for p in parts]  # `S[a].M[b]`: the member's arguments
                    else:
                        args = [self.type_arg(p) for p in parts]
                elif type_name(tr) == "trailer" and tr.children[0].value == "(" and name == "origin_of":
                    return A.TypeRef("origin_of", [], self.sp(n))  # an origin argument (ignored by the model)
                elif type_name(tr) == "trailer" and tr.children[0].value == "(" and name == "type_of" \
                        and len(tr.children) == 3:
                    return A.TypeRef("type_of", [], self.sp(n), expr=self.expr(tr.children[1]))  # `type_of(x)`
                else:
                    raise self.unsupported(tr, "type expression")
            return A.TypeRef(name, args, self.sp(n), margs=margs)
        if t == "atom" and len(n.children) == 2 and isinstance(n.children[0], Leaf) and n.children[0].value == "." \
                and isinstance(n.children[1], Leaf) and type_name(n.children[1]) == "NAME":
            return A.TypeRef(f"DType.{n.children[1].value}", [], self.sp(n))  # `.float32`: the DType member
        if t == "atom" and n.children[0].value == "(":
            raise self.unsupported(n, "tuple type syntax")
        if t in ("type_and_expr", "and_expr"):
            parts = [c for c in n.children if not (isinstance(c, Leaf) and c.value == "&")]
            return A.TypeRef("&", [self.typeref(p) for p in parts], self.sp(n))
        if t == "functype":
            ch = n.children
            if ch[0].value != "def":
                raise self.unsupported(n, "function type")
            close = next(k for k, c in enumerate(ch) if isinstance(c, Leaf) and c.value == ")")
            args: list[A.TypeRef] = []
            for c in ch[2:close]:
                if isinstance(c, Leaf) and c.value == ",":
                    continue
                if not isinstance(c, Leaf) and type_name(c) in ("typedargslist", "arglist", "typelist", "subscriptlist"):
                    for cc in c.children:
                        if not (isinstance(cc, Leaf) and cc.value == ","):
                            args.append(self.typeref(cc))
                else:
                    args.append(self.typeref(c))
            ret = None
            thin = False
            raises, raises_type = False, None
            k = close + 1
            while k < len(ch):
                c = ch[k]
                if isinstance(c, Leaf) and c.value == "thin":
                    thin = True
                elif isinstance(c, Leaf) and c.value == "capturing":
                    # `capturing[_]`: the function may capture (every nested def is a closure here)
                    if k + 1 < len(ch) and isinstance(ch[k + 1], Leaf) and ch[k + 1].value == "[":
                        k = next(j for j in range(k + 1, len(ch)) if isinstance(ch[j], Leaf) and ch[j].value == "]")
                elif isinstance(c, Leaf) and c.value == "raises":
                    raises = True
                elif type_name(c) == "named_effect" and str(c).strip().startswith("abi("):
                    pass  # `abi("C")` (calling convention only)
                elif not isinstance(c, Leaf) and type_name(c) == "global_effect_keyword" \
                        and isinstance(c.children[0], Leaf) and c.children[0].value == "raises" and len(c.children) == 2:
                    raises, raises_type = True, self.typeref(c.children[1])  # `raises E`
                elif isinstance(c, Leaf) and c.value == "->":
                    ret = self.typeref(ch[k + 1])
                    k += 1
                else:
                    raise self.unsupported(c, "function type effect")
                k += 1
            return A.TypeRef("def", args, self.sp(n), ret=ret, thin=thin, raises=raises, raises_type=raises_type)
        if t == "star_expr" and len(n.children) == 2:
            return A.TypeRef("*", [self.typeref(n.children[1])], self.sp(n))  # `*Ts`: a pack of the types Ts
        raise self.unsupported(n, f"type expression `{t}`")

    def type_arg(self, p: NL) -> A.TypeRef:
        """One `[...]` argument of a type: a type, a number, `name=value` (`mut=True`), or `_`."""
        if type_name(p) == "subscript" and len(p.children) == 3 and isinstance(p.children[1], Leaf) \
                and p.children[1].value == "=":
            val = p.children[2]
            vs = val.value if isinstance(val, Leaf) else "".join(l.value for l in val.leaves())
            return A.TypeRef(f"{p.children[0].value}={vs}", [], self.sp(p))
        if self._is_value(p):
            return self._value_typeref(p)
        if type_name(p) == "atom" and [getattr(c, "value", None) for c in p.children] == [".", ".", "."]:
            return A.TypeRef("...", [], self.sp(p))  # unbound: every remaining parameter
        if type_name(p) in ("arith_expr", "term", "shift_expr", "factor") or (
                type_name(p) == "power" and isinstance(p.children[0], Leaf) and type_name(p.children[0]) == "NAME"
                and len(p.children) == 2 and type_name(p.children[1]) == "trailer"
                and p.children[1].children[0].value == "." and p.children[1].children[1].value in ("length", "size")):
            return A.TypeRef("<expr>", [], self.sp(p), expr=self.expr(p))  # a parameter expression
        if isinstance(p, Leaf) and type_name(p) == "STRING":
            return A.TypeRef(p.value, [], self.sp(p))  # a string parameter (`AtomicInvariant[K, V, "pred"]`)
        return self.typeref(p)

    @staticmethod
    def _is_value(n: NL) -> bool:
        return isinstance(n, Leaf) and type_name(n) == "NUMBER"

    def _value_typeref(self, n: NL) -> A.TypeRef:
        return A.TypeRef(n.value, [], self.sp(n))

    # ------------------------------------------------------------ statements

    def suite(self, n: NL) -> list[A.Stmt]:
        if type_name(n) != "suite":
            return self.stmt(n)
        out: list[A.Stmt] = []
        stmts = self.sig(n)
        # A leading docstring is not a statement.
        if stmts and type_name(stmts[0]) == "simple_stmt":
            first = self.sig(stmts[0])
            if len(first) == 1 and type_name(first[0]) == "STRING":
                stmts = stmts[1:]
        for s in stmts:
            out.extend(self.stmt(s))
        return out

    def stmt(self, n: NL) -> list[A.Stmt]:
        t = type_name(n)
        if t == "simple_stmt":
            out: list[A.Stmt] = []
            for s in self.sig(n):
                if isinstance(s, Leaf) and s.value == ";":
                    continue
                r = self.small_stmt(s)
                out.extend(r if isinstance(r, list) else [r])  # (a chained `var` is several declarations)
            return out
        if t == "if_stmt":
            return [self.if_stmt(n)]
        if t == "while_stmt":
            return [self.while_stmt(n)]
        if t == "for_stmt":
            return [self.for_stmt(n)]
        if t == "try_stmt":
            return [self.try_stmt(n)]
        if t == "funcdef":
            return [A.NestedDef(self.sp(n), self.funcdef(n, []))]
        if t == "decorated":
            decos, target = self.decorators(n)
            if type_name(target) != "funcdef":
                raise self.unsupported(n, "decorated local declaration")
            return [A.NestedDef(self.sp(n), self.funcdef(target, decos))]
        if t == "with_stmt":
            return [self.with_stmt(n)]
        if t in ("async_stmt", "async_funcdef"):
            raise self.unsupported(n, "nested async functions, `async for` and `async with`")
        if t == "match_stmt":
            return [self.match_stmt(n)]
        if t == "comptime_stmt":
            return [self.comptime_stmt(n)]
        raise self.unsupported(n, f"statement `{t}`")

    def comptime_stmt(self, n: NL) -> A.Stmt:
        inner = n.children[1]
        t = type_name(inner)
        sp = self.sp(n)
        if t == "for_stmt":
            f = self.for_stmt(inner)
            if f.orelse or f.target_kind != "plain":
                raise self.unsupported(inner, "`comptime for` with else or var/ref target")
            if f.specs.invariants or f.specs.decreases or f.specs.ensures:
                raise self.unsupported(inner, "loop specs on `comptime for` (it is unrolled)")
            return A.ComptimeFor(sp, f.target, f.iter, f.body)
        if t == "if_stmt":
            i = self.if_stmt(inner)
            return self._comptime_if(i)
        if t == "comptime_assert_stmt_body":
            ch = inner.children
            msg = None
            if len(ch) >= 4:
                m = self.expr(ch[3])
                if not isinstance(m, A.StrLit):
                    raise self.unsupported(ch[3], "comptime assert message")
                msg = m.value
            return A.ComptimeAssert(sp, self.expr(ch[1]), msg)
        if t == "alias_stmt_body":
            ch = inner.children
            if len(ch) >= 4 and type_name(ch[1]) == "metaparams":
                cd = self.comptime(n) if type_name(n) == "comptime_stmt" else None
                if cd is None or not cd.params:
                    raise self.unsupported(inner, "parametric local comptime declaration")
                return A.ComptimeLocal(sp, cd.name, cd.value, cd.type, cd.params)
            if len(ch) == 3:
                return A.ComptimeLocal(sp, ch[0].value, self.expr(ch[2]))
            if len(ch) == 5 and isinstance(ch[1], Leaf) and ch[1].value == ":" and ch[3].value == "=":
                # `comptime Z: T = v`: Mojo checks that v fits T; the value is used as an exact constant
                return A.ComptimeLocal(sp, ch[0].value, self.expr(ch[4]), self.typeref(ch[2]))
            raise self.unsupported(inner, "typed local comptime declaration")
        if t == "match_stmt":
            m = self.match_stmt(inner, general=True)
            if isinstance(m, A.Match):
                raise self.unsupported(inner, "`comptime match` form")
            return A.ComptimeMatch(sp, m.subject, m.cases)
        raise self.unsupported(n, f"comptime `{t}`")

    def _comptime_if(self, i: A.If) -> A.ComptimeIf:
        orelse = i.orelse
        if len(orelse) == 1 and isinstance(orelse[0], A.If):
            orelse = [self._comptime_if(orelse[0])]  # elif chains stay comptime
        return A.ComptimeIf(i.span, i.test, i.body, orelse)

    def match_stmt(self, n: NL, general: bool = False) -> Union[A.Match, A.XMatch]:
        if not general:
            try:
                return self.match_stmt_simple(n)
            except Unsupported:
                pass
        # general patterns
        ch = n.children
        if type_name(ch[1]) == "subject_expr":
            # `match a, b:`: a tuple subject
            subject: A.Expr = A.TupleLit(self.sp(ch[1]), [self.expr(c) for c in ch[1].children
                                                          if not (isinstance(c, Leaf) and c.value == ",")])
        else:
            subject = self.expr(ch[1])
        xcases = []
        for cb in ch[3:]:
            if type_name(cb) != "case_block":
                continue
            parts = cb.children
            colon = next(k for k, c in enumerate(parts) if isinstance(c, Leaf) and c.value == ":")
            guard = None
            pat_nodes = parts[1:colon]
            if len(pat_nodes) >= 3 and isinstance(pat_nodes[-2], Leaf) and pat_nodes[-2].value == "if":
                guard = self.expr(pat_nodes[-1])
                pat_nodes = pat_nodes[:-2]
            elif type_name(pat_nodes[-1]) == "guard":
                guard = self.expr(pat_nodes[-1].children[1])
                pat_nodes = pat_nodes[:-1]
            if len(pat_nodes) != 1:
                raise self.unsupported(cb, "case pattern")
            xcases.append((self.xpattern(pat_nodes[0]), guard, self.suite(parts[colon + 1])))
        return A.XMatch(self.sp(n), subject, xcases)

    def xpattern(self, n: NL) -> A.XPat:
        """A general match pattern."""
        t = type_name(n)
        lv = n.value if isinstance(n, Leaf) else None
        if t == "NAME":
            if lv == "_":
                return A.XPat("wild")
            if lv in ("True", "False"):
                return A.XPat("value", self.expr(n))
            return A.XPat("bind", name=lv)
        if t in ("NUMBER", "STRING") or (t == "factor" and n.children[0].value in ("-", "+")):
            return A.XPat("value", self.expr(n))
        if t == "factor" and n.children[0].value == "==":
            return A.XPat("eq", self.expr(n.children[1]))
        if t == "expr" and len(n.children) == 2 and isinstance(n.children[0], Leaf) \
                and n.children[0].value in ("ref", "var") and type_name(n.children[1]) == "NAME":
            return A.XPat("bind", name=n.children[1].value, conv=n.children[0].value)
        if t == "pattern" and len(n.children) == 3 and n.children[1].value == "as":
            return A.XPat("as", name=n.children[2].value, subs=[self.xpattern(n.children[0])])
        if t in ("or_expr", "or_pattern"):
            return A.XPat("or", subs=[self.xpattern(c) for c in n.children if not (isinstance(c, Leaf) and c.value == "|")])
        if t == "patterns":
            return A.XPat("tuple", subs=[self.xpattern(c) for c in n.children if not (isinstance(c, Leaf) and c.value == ",")])
        if t == "atom" and n.children[0].value in ("(", "[", "{"):
            open_ = n.children[0].value
            inner = n.children[1] if len(n.children) == 3 else None
            items = [] if inner is None else ([c for c in inner.children if not (isinstance(c, Leaf) and c.value == ",")]
                                               if type_name(inner) in ("testlist_gexp", "listmaker", "dictsetmaker")
                                               else [inner])
            if open_ == "(" and inner is not None and type_name(inner) != "testlist_gexp":
                return self.xpattern(inner)  # parenthesized
            if open_ == "[":
                subs, star, sname = [], -1, ""
                for k, it in enumerate(items):
                    if type_name(it) == "star_expr":
                        if star >= 0 or type_name(it.children[1]) != "NAME":
                            raise self.unsupported(it, "list pattern with several `*` parts")
                        star, sname = k, it.children[1].value
                        subs.append(A.XPat("wild"))
                    else:
                        subs.append(self.xpattern(it))
                return A.XPat("list", name=sname, subs=subs, star=star)
            return A.XPat("tuple" if open_ == "(" else "brace", subs=[self.xpattern(it) for it in items])
        if t == "atom" and len(n.children) == 2 and n.children[0].value == ".":
            return A.XPat("member", name=n.children[1].value)
        if t == "power" and type_name(n.children[0]) == "atom" and n.children[0].children[0].value == "." \
                and len(n.children) == 2 and n.children[1].children[0].value == "(":
            tr = n.children[1]
            items = [] if len(tr.children) == 2 else (
                [c for c in tr.children[1].children if not (isinstance(c, Leaf) and c.value == ",")]
                if type_name(tr.children[1]) == "arglist" else [tr.children[1]])
            return A.XPat("case", name=n.children[0].children[1].value, subs=[self.xpattern(it) for it in items])
        if t == "power" and isinstance(n.children[0], Leaf) and type_name(n.children[0]) == "NAME" \
                and n.children[-1].children[0].value == "(" and all(type_name(c) == "trailer" for c in n.children[1:]):
            sp = self.sp(n)
            ty: A.Expr = A.Name(sp, n.children[0].value)
            if len(n.children) == 3 and n.children[1].children[0].value == "[":
                inner = n.children[1].children[1]
                items = [inner] if type_name(inner) != "subscriptlist" else \
                    [c for c in inner.children if not (isinstance(c, Leaf) and c.value == ",")]
                ty = A.Subscript(sp, ty, [self.expr(x) for x in items])
            elif len(n.children) != 2:
                raise self.unsupported(n, "struct pattern")
            call = n.children[-1]
            args = [] if len(call.children) == 2 else (
                [c for c in call.children[1].children if not (isinstance(c, Leaf) and c.value == ",")]
                if type_name(call.children[1]) == "arglist" else [call.children[1]])
            fields, pos = [], []
            for a in args:
                if type_name(a) == "argument" and len(a.children) == 3 and a.children[1].value == "=":
                    fields.append((a.children[0].value, self.xpattern(a.children[2])))
                else:
                    pos.append(self.xpattern(a))
            return A.XPat("struct", ty, fields=fields, subs=pos)
        if t == "power":
            return A.XPat("value", self.expr(n))  # `Color.Red`, `T.x`: compared with `==`
        raise self.unsupported(n, "pattern")

    def match_stmt_simple(self, n: NL) -> A.Match:
        ch = n.children
        subject = self.expr(ch[1])
        cases = []
        for cb in ch[3:]:
            if type_name(cb) != "case_block":
                if isinstance(cb, Leaf) and not cb.value.strip():
                    continue
                if type_name(cb) in ("NEWLINE", "INDENT", "DEDENT"):
                    continue
                raise self.unsupported(cb, "match body")
            parts = cb.children
            colon = next(k for k, c in enumerate(parts) if isinstance(c, Leaf) and c.value == ":")
            guard = None
            pat_nodes = parts[1:colon]
            if len(pat_nodes) >= 3 and isinstance(pat_nodes[-2], Leaf) and pat_nodes[-2].value == "if":
                guard = self.expr(pat_nodes[-1])
                pat_nodes = pat_nodes[:-2]
            elif type_name(pat_nodes[-1]) == "guard":
                guard = self.expr(pat_nodes[-1].children[1])
                pat_nodes = pat_nodes[:-1]
            if len(pat_nodes) != 1:
                raise self.unsupported(cb, "case pattern")
            pats = self.patterns(pat_nodes[0])
            cases.append((pats, guard, self.suite(parts[colon + 1])))
        return A.Match(self.sp(n), subject, cases)

    def patterns(self, n: NL) -> list[A.Pattern]:
        if type_name(n) in ("or_expr", "or_pattern"):
            out: list[A.Pattern] = []
            for c in n.children:
                if isinstance(c, Leaf) and c.value == "|":
                    continue
                out.extend(self.patterns(c))
            return out
        if isinstance(n, Leaf) and type_name(n) == "NAME":
            if n.value == "_":
                return [A.Pattern("wild")]
            if n.value in ("True", "False"):
                return [A.Pattern("literal", self.expr(n))]
            return [A.Pattern("name", name=n.value)]
        if isinstance(n, Leaf) and type_name(n) == "NUMBER":
            return [A.Pattern("literal", self.expr(n))]
        if type_name(n) == "factor" and n.children[0].value in ("-", "+"):
            return [A.Pattern("literal", self.expr(n))]
        # `.None` / `.Some(v)`
        if type_name(n) == "atom" and len(n.children) == 2 and n.children[0].value == ".":
            return [A.Pattern("case", name=n.children[1].value)]
        if type_name(n) == "power" and type_name(n.children[0]) == "atom" and n.children[0].children[0].value == ".":
            cname = n.children[0].children[1].value
            tr = n.children[1]
            binders: list[str] = []
            if len(n.children) != 2 or tr.children[0].value != "(":
                raise self.unsupported(n, "enum case pattern")
            if len(tr.children) == 3:
                inner = tr.children[1]
                items = [inner] if isinstance(inner, Leaf) else [c for c in inner.children
                                                                 if not (isinstance(c, Leaf) and c.value == ",")]
                for it in items:
                    if not (isinstance(it, Leaf) and type_name(it) == "NAME"):
                        raise self.unsupported(it, "nested pattern (bind a name)")
                    binders.append(it.value)
            return [A.Pattern("case", name=cname, binders=binders)]
        # `S(a=x, b=var y, c=_)` / `S[T](...)`: a struct pattern binding fields by name
        if type_name(n) == "power" and isinstance(n.children[0], Leaf) and type_name(n.children[0]) == "NAME" \
                and 2 <= len(n.children) <= 3 and n.children[-1].children[0].value == "(":
            sp = self.sp(n)
            ty: A.Expr = A.Name(sp, n.children[0].value)
            if len(n.children) == 3:
                tr = n.children[1]
                if tr.children[0].value != "[":
                    raise self.unsupported(n, "struct pattern")
                inner = tr.children[1]
                items = [inner] if type_name(inner) != "subscriptlist" else \
                    [c for c in inner.children if not (isinstance(c, Leaf) and c.value == ",")]
                ty = A.Subscript(sp, ty, [self.expr(x) for x in items])
            call = n.children[-1]
            fields: list[tuple[str, str, bool]] = []
            if len(call.children) == 3:
                inner = call.children[1]
                args = [inner] if type_name(inner) == "argument" else \
                    [c for c in inner.children if not (isinstance(c, Leaf) and c.value == ",")]
                for a in args:
                    if type_name(a) != "argument" or len(a.children) != 3 or a.children[1].value != "=":
                        raise self.unsupported(a, "struct pattern field (write `field=name`)")
                    fname, sub = a.children[0].value, a.children[2]
                    if isinstance(sub, Leaf) and type_name(sub) == "NAME":
                        fields.append((fname, sub.value, False))
                    elif type_name(sub) == "expr" and len(sub.children) == 2 and sub.children[0].value == "var" \
                            and isinstance(sub.children[1], Leaf):
                        fields.append((fname, sub.children[1].value, True))
                    else:
                        raise self.unsupported(sub, "nested pattern in a struct pattern (bind a name)")
            return [A.Pattern("struct", value=ty, fields=fields)]
        raise self.unsupported(n, "pattern (literals, `_`, `.Case(x)`, struct patterns and `|` are supported)")

    def small_stmt(self, n: NL) -> A.Stmt:
        sp = self.sp(n)
        if isinstance(n, Leaf) and n.value == "raise":
            return A.Raise(sp, None)  # a bare `raise` (re-raise in an `except` block)
        if isinstance(n, Leaf):
            if n.value == "pass":
                return A.Pass(sp)
            if n.value == "break":
                return A.Break(sp)
            if n.value == "continue":
                return A.Continue(sp)
            if n.value == "return":
                return A.Return(sp, None)  # bare `return`
            if type_name(n) == "STRING":
                return A.Pass(sp)  # a string literal statement (a docstring anywhere): no effect
            return self.expr_stmt_from(self.expr(n), sp)
        t = type_name(n)
        if t == "return_stmt":
            return A.Return(sp, self.expr(n.children[1]) if len(n.children) > 1 else None)
        if t == "raise_stmt":
            if len(n.children) > 2:
                raise self.unsupported(n, "`raise ... from ...`")
            return A.Raise(sp, self.expr(n.children[1]) if len(n.children) > 1 else None)
        if t == "expr_stmt":
            return self.expr_stmt(n)
        if t in ("import_name", "import_from"):
            self.local_imports.append(self.import_(n))
            return A.Pass(sp)
        if t == "assert_stmt":
            # Mojo's `assert c[, msg]` (debug_assert; a runtime no-op by default) is a Verus proof obligation.
            return A.SpecStmt(sp, "prove", [self.expr(n.children[1])])
        if t in ("global_stmt", "del_stmt", "nonlocal_stmt"):
            raise self.unsupported(n, f"`{n.children[0].value}` statement")
        return self.expr_stmt_from(self.expr(n), sp)

    def expr_stmt_from(self, e: A.Expr, sp: Span) -> A.Stmt:
        if isinstance(e, A.Call) and isinstance(e.func, A.Name) and e.func.id in (BODY_SPEC_CALLS | LOOP_SPEC_CALLS):
            return A.SpecStmt(sp, e.func.id, e.args, e.kwargs)
        return A.ExprStmt(sp, e)

    def destructuring_var(self, atom: NL, value_node: NL, sp: Span) -> Optional[list[A.Stmt]]:
        """`var (a, b) = e` (a tuple) and `var [first, *mid, last] = xs` (a List: Mojo raises "list pattern does
        not match value length" when the length does not fit; the starred name gets a copy of the middle)."""
        open_ = atom.children[0].value
        inner = atom.children[1] if len(atom.children) == 3 else None
        items = [] if inner is None else ([c for c in inner.children if not (isinstance(c, Leaf) and c.value == ",")]
                                         if type_name(inner) in ("testlist_gexp", "listmaker") else [inner])
        if open_ == "(":
            if not items or not all(isinstance(c, Leaf) and type_name(c) == "NAME" for c in items):
                return None
            return [A.VarDeclTuple(sp, [c.value for c in items], self.expr(value_node))]
        if open_ != "[":
            return None
        names: list[tuple[str, bool]] = []
        for c in items:
            if isinstance(c, Leaf) and type_name(c) == "NAME":
                names.append((c.value, False))
            elif type_name(c) == "star_expr" and isinstance(c.children[1], Leaf):
                names.append((c.children[1].value, True))
            else:
                return None
        stars = [i for i, (_, st) in enumerate(names) if st]
        if len(stars) > 1:
            raise self.unsupported(atom, "two starred names in a list pattern")
        val = self.expr(value_node)
        # the value once: a variable is used as is, anything else is bound first
        src = val.id if isinstance(val, A.Name) else f"lp_{sp.line}_{sp.col}_pattern"
        S = lambda: A.Name(sp, src)
        ln = A.Call(sp, A.Name(sp, "len"), [S()], [])
        fixed = len(names) - len(stars)
        bad = A.Compare(sp, ln, ["<" if stars else "!="], [A.IntLit(sp, fixed)])
        out: list[A.Stmt] = ([] if isinstance(val, A.Name) else [A.VarDecl(sp, src, None, val)]) + [
            A.If(sp, bad, [A.Raise(sp, A.Call(sp, A.Name(sp, "Error"), [
                A.StrLit(sp, "list pattern does not match value length")], []))], [])]
        star = stars[0] if stars else len(names)
        after = len(names) - star - 1
        for i, (nm, st) in enumerate(names):
            if st:
                # the starred name is a view of the middle elements (a Span: observed, Mojo 1.2, it sees later
                # writes to the List); the other names are copies
                hi = A.BinOp(sp, "-", ln, A.IntLit(sp, after)) if after else ln
                out.append(A.VarDecl(sp, nm, None, A.Subscript(sp, S(), [A.Slice(sp, A.IntLit(sp, i), hi, None)])))
            elif i < star:
                out.append(A.VarDecl(sp, nm, None, A.Subscript(sp, S(), [A.IntLit(sp, i)])))
            else:
                out.append(A.VarDecl(sp, nm, None, A.Subscript(sp, S(), [A.BinOp(sp, "-", ln, A.IntLit(sp, len(names) - i))])))
        return out

    def expr_stmt(self, n: NL) -> A.Stmt:
        ch = n.children
        sp = self.sp(n)
        lhs = ch[0]
        # var declarations: `var x = e`, `var x: T`, `var x: T = e`
        if type_name(lhs) == "expr" and isinstance(lhs.children[0], Leaf) and lhs.children[0].value in ("var", "ref") \
                and len(ch) > 3 and len(ch) % 2 == 1 and all(isinstance(c, Leaf) and c.value == "=" for c in ch[1::2]) \
                and all(type_name(c) == "expr" and len(c.children) == 2 and isinstance(c.children[0], Leaf)
                        and c.children[0].value in ("var", "ref") and isinstance(c.children[1], Leaf)
                        for c in ch[0:-1:2]) and ch[-3].children[0].value == "var":
            # `var x = var y = var z = e`: e once, then each name a copy of the next (right to left); a `ref`
            # name is bound to the next one's storage
            decls = [(c.children[0].value, c.children[1].value) for c in ch[0:-1:2]]
            out: list[A.Stmt] = [A.VarDecl(sp, decls[-1][1], None, self.expr(ch[-1]))]
            for k in range(len(decls) - 2, -1, -1):
                out.append(A.VarDecl(sp, decls[k][1], None, A.Name(sp, decls[k + 1][1]), is_ref=decls[k][0] == "ref"))
            return out  # type: ignore[return-value]
        if type_name(lhs) == "expr" and isinstance(lhs.children[0], Leaf) and lhs.children[0].value == "var" \
                and len(lhs.children) == 2 and type_name(lhs.children[1]) == "atom" and len(ch) == 3 \
                and ch[1].value == "=":
            r = self.destructuring_var(lhs.children[1], ch[2], sp)
            if r is not None:
                return r  # type: ignore[return-value]
        if type_name(lhs) == "expr" and isinstance(lhs.children[0], Leaf) and lhs.children[0].value == "var":
            if len(lhs.children) != 2 or not isinstance(lhs.children[1], Leaf):
                raise self.unsupported(lhs, "destructuring `var` declaration (phase 2)")
            name = lhs.children[1].value
            if len(ch) == 3 and ch[1].value == "=":
                value = self.expr(ch[2])
                if isinstance(value, A.Call) and isinstance(value.func, A.Name) and value.func.id == "ghost":
                    return A.SpecStmt(sp, "ghost", value.args, target=name, is_decl=True)
                if name == "_":
                    return A.Discard(sp, value)  # `var _ = e`: evaluated and dropped, like `_ = e`
                return A.VarDecl(sp, name, None, value)
            if len(ch) == 2 and type_name(ch[1]) == "annassign":
                ann = ch[1].children
                typ = self.typeref(ann[1])
                val = self.expr(ann[3]) if len(ann) == 4 else None
                if val is not None and typ.name in ("Dict", "Set") and not typ.args \
                        and isinstance(val, (A.DictLit, A.SetLit)):
                    typ = None  # `var d: Dict = {...}`: Mojo infers the parameters from the literal, as here
                elif val is not None and typ.name == "List" and not typ.args and isinstance(val, A.ListLit) and val.elts:
                    typ = A.TypeRef("List", [A.TypeRef("m2v_infer", [], sp)], sp)  # `var xs: List = [1, 2]`
                return A.VarDecl(sp, name, typ, val)
            raise self.unsupported(n, "var declaration form")
        if type_name(lhs) == "testlist_star_expr_stmt":
            if len(ch) != 3 or ch[1].value != "=":
                raise self.unsupported(n, "tuple assignment form")
            parts = [c for c in lhs.children if not (isinstance(c, Leaf) and c.value == ",")]
            value = self.expr(ch[2])
            first = parts[0]
            if type_name(first) == "expr" and isinstance(first.children[0], Leaf) and first.children[0].value == "var":
                names = [first.children[1].value]
                for p in parts[1:]:
                    if not (isinstance(p, Leaf) and type_name(p) == "NAME"):
                        raise self.unsupported(p, "destructuring target")
                    names.append(p.value)
                return A.VarDeclTuple(sp, names, value)
            return A.Assign(sp, A.TupleLit(self.sp(lhs), [self.expr(p) for p in parts]), value)
        if type_name(lhs) == "expr" and isinstance(lhs.children[0], Leaf) and lhs.children[0].value == "ref":
            if len(ch) != 3 or ch[1].value != "=" or len(lhs.children) != 2 or not isinstance(lhs.children[1], Leaf):
                raise self.unsupported(lhs, "`ref` binding form (write `ref x = place`)")
            return A.VarDecl(sp, lhs.children[1].value, None, self.expr(ch[2]), is_ref=True)
        if len(ch) == 2 and type_name(ch[1]) == "annassign":
            raise self.unsupported(n, "annotated assignment without `var`")
        if len(ch) == 3:
            op = ch[1].value
            if op == "=":
                if isinstance(lhs, Leaf) and lhs.value == "_":
                    return A.Discard(sp, self.expr(ch[2]))
                target = self.expr(lhs)
                value = self.expr(ch[2])
                if isinstance(value, A.Call) and isinstance(value.func, A.Name) and value.func.id == "ghost":
                    if isinstance(target, A.Attribute):
                        return A.Assign(sp, target, value)  # a ghost field of a token place (Phase 5d)
                    if not isinstance(target, A.Name):
                        raise self.unsupported(lhs, "ghost assignment to a non-variable")
                    return A.SpecStmt(sp, "ghost", value.args, target=target.id)
                if isinstance(target, A.TupleLit):
                    return A.Assign(sp, target, value)  # `(a, b) = (x, y)`: as `a, b = x, y`
                return A.Assign(sp, target, value)
            if op.endswith("=") and op not in ("==", "!=", "<=", ">="):
                return A.AugAssign(sp, self.expr(lhs), op[:-1], self.expr(ch[2]))
        if len(ch) > 3 and all(isinstance(c, Leaf) and c.value == "=" for c in ch[1::2]):
            raise self.unsupported(n, "chained assignment `a = b = c`")
        raise self.unsupported(n, "assignment form")

    def if_case_part(self, c: NL) -> tuple[Optional[A.XPat], A.Expr]:
        """An `if` / `elif` test: a condition, or `case P = e` (if_condition)."""
        if type_name(c) == "if_condition":
            cc = c.children
            if len(cc) != 4 or cc[0].value != "case" or cc[2].value != "=":
                raise self.unsupported(c, "`if case` form")
            return self.xpattern(cc[1]), self.expr(cc[3])
        return None, self.expr(c)

    def if_stmt(self, n: NL) -> Union[A.If, A.IfCase]:
        ch = n.children
        if any(type_name(c) == "if_condition" for c in ch):
            br: list[tuple[Optional[A.XPat], A.Expr, list[A.Stmt]]] = []
            orelse_c: list[A.Stmt] = []
            i = 0
            while i < len(ch):
                kw = ch[i].value
                if kw in ("if", "elif"):
                    pat, test = self.if_case_part(ch[i + 1])
                    br.append((pat, test, self.suite(ch[i + 3])))
                    i += 4
                elif kw == "else":
                    orelse_c = self.suite(ch[i + 2])
                    i += 3
                else:
                    raise self.unsupported(ch[i], "if statement")
            return A.IfCase(self.sp(n), br, orelse_c)
        # if test : suite (elif test : suite)* (else : suite)?
        branches: list[tuple[A.Expr, list[A.Stmt], Span]] = []
        orelse: list[A.Stmt] = []
        i = 0
        while i < len(ch):
            kw = ch[i].value
            if kw in ("if", "elif"):
                branches.append((self.expr(ch[i + 1]), self.suite(ch[i + 3]), self.sp(ch[i])))
                i += 4
            elif kw == "else":
                orelse = self.suite(ch[i + 2])
                i += 3
            else:
                raise self.unsupported(ch[i], "if statement")
        node: list[A.Stmt] = orelse
        for test, body, sp in reversed(branches):
            node = [A.If(sp, test, body, node)]
        result = node[0]
        assert isinstance(result, A.If)
        return result

    def loop_specs(self, body: list[A.Stmt]) -> tuple[A.LoopSpecs, list[A.Stmt]]:
        specs = A.LoopSpecs()
        i = 0
        while i < len(body) and isinstance(body[i], A.SpecStmt) and body[i].kind in LOOP_SPEC_CALLS:
            s = body[i]
            assert isinstance(s, A.SpecStmt)
            {"invariant": specs.invariants, "loop_ensures": specs.ensures,
             "decreases": specs.decreases}[s.kind].extend(s.args)
            i += 1
        for s in body[i:]:
            if isinstance(s, A.SpecStmt) and s.kind in LOOP_SPEC_CALLS:
                raise Unsupported(s.span, f"`{s.kind}(...)` must be one of the leading statements of the loop body")
        return specs, body[i:]

    def while_stmt(self, n: NL) -> Union[A.While, A.WhileCase]:
        ch = n.children
        if type_name(ch[1]) == "if_condition":
            pat, subj = self.if_case_part(ch[1])
            assert pat is not None
            wspecs, wbody = self.loop_specs(self.suite(ch[3]))
            orelse = self.suite(ch[6]) if len(ch) > 4 else []
            return A.WhileCase(self.sp(n), pat, subj, wbody, wspecs, orelse)
        test = self.expr(ch[1])
        specs, body = self.loop_specs(self.suite(ch[3]))
        orelse = self.suite(ch[6]) if len(ch) > 4 else []
        return A.While(self.sp(n), test, body, orelse, specs)

    def for_stmt(self, n: NL) -> A.For:
        ch = n.children
        target = ch[1]
        kind = "plain"
        if type_name(target) == "expr" and isinstance(target.children[0], Leaf) \
                and target.children[0].value in ("var", "ref") and len(target.children) == 2:
            kind = target.children[0].value
            target = target.children[1]
        targets: list[str] = []
        if type_name(target) == "exprlist" and kind == "plain":
            names = [c for c in target.children if not (isinstance(c, Leaf) and c.value == ",")]
            if all(isinstance(c, Leaf) and type_name(c) == "NAME" for c in names) and len(names) >= 2:
                targets = [c.value for c in names]  # `for i, x in enumerate(xs)` (emit.for_tuple)
        if not targets and (not isinstance(target, Leaf) or type_name(target) != "NAME"):
            raise self.unsupported(target, "for-loop target other than a single name")
        it = self.expr(ch[3])
        specs, body = self.loop_specs(self.suite(ch[5]))
        orelse = self.suite(ch[8]) if len(ch) > 6 else []
        if orelse and isinstance(it, A.Call) and isinstance(it.func, A.Name) and it.func.id == "range":
            # Mojo 1.2's optimizer drops the `else` of `for ... in range(...)` in many programs (it runs at -O0;
            # tests/facts/qa_for_range_else.mojo); List, Span, Dict and user-iterator loops keep it, except
            # register-passable user iterators (rejected in emit.for_iter)
            raise self.unsupported(ch[6], "`for ... in range(...)` with `else` (Mojo 1.2 skips the `else` "
                                          "block when optimizing; use a flag or a `while` loop)")
        if targets:
            return A.For(self.sp(n), "", it, body, orelse, specs, kind, targets)
        return A.For(self.sp(n), target.value, it, body, orelse, specs, kind)

    def with_stmt(self, n: NL) -> A.With:
        ch = n.children
        if len(ch) != 4:
            raise self.unsupported(n, "`with` with several context managers")
        item = ch[1]
        target = None
        if type_name(item) == "asexpr_test":
            mgr = self.expr(item.children[0])
            tgt = item.children[2]
            if not (isinstance(tgt, Leaf) and type_name(tgt) == "NAME"):
                raise self.unsupported(tgt, "`with ... as` target other than a name")
            target = tgt.value
        else:
            mgr = self.expr(item)
        return A.With(self.sp(n), mgr, target, self.suite(ch[3]))

    def try_stmt(self, n: NL) -> A.Try:
        ch = n.children
        body = self.suite(ch[2])
        handler_name = None
        handler = None
        orelse: list[A.Stmt] = []
        final: list[A.Stmt] = []
        i = 3
        while i < len(ch):
            c = ch[i]
            if type_name(c) == "except_clause":
                if handler is not None:
                    raise self.unsupported(c, "multiple except clauses")
                parts = c.children
                if len(parts) == 2:
                    handler_name = parts[1].value
                elif len(parts) > 2:
                    raise self.unsupported(c, "typed except clause (phase 2)")
                handler = self.suite(ch[i + 2])
                i += 3
            elif isinstance(c, Leaf) and c.value == "except":
                handler = self.suite(ch[i + 2])
                i += 3
            elif isinstance(c, Leaf) and c.value == "else":
                orelse = self.suite(ch[i + 2])
                i += 3
            elif isinstance(c, Leaf) and c.value == "finally":
                final = self.suite(ch[i + 2])
                i += 3
            else:
                raise self.unsupported(c, "try statement")
        return A.Try(self.sp(n), body, handler_name, handler, orelse, final)

    # ------------------------------------------------------------ expressions

    def expr(self, n: NL) -> A.Expr:
        sp = self.sp(n)
        if isinstance(n, Leaf):
            return self.leaf_expr(n)
        t = type_name(n)
        ch = n.children
        if t in ("arith_expr", "term", "shift_expr", "and_expr", "xor_expr", "expr", "or_expr"):
            if t == "xor_expr" and len(ch) == 2 and ch[1].value == "^":
                inner = self.expr(ch[0])
                if isinstance(inner, A.Await):
                    return A.Await(sp, A.Transfer(sp, inner.value))  # `await c^` binds as `await (c^)`
                return A.Transfer(sp, inner)
            if t == "xor_expr" and len(ch) >= 4 and ch[1].value == "^" and isinstance(ch[2], Leaf) and ch[2].value == "." \
                    and isinstance(ch[3], Leaf):
                # `t^.consume(args)`: a method call on a transferred value (token destructors, `into_inner`)
                e: A.Expr = A.Attribute(sp, A.Transfer(sp, self.expr(ch[0])), ch[3].value)
                for tr in ch[4:]:
                    if type_name(tr) == "trailer" and tr.children[0].value == "(":
                        args, kwargs = self.call_args(tr)
                        e = A.Call(sp, e, args, kwargs)
                    else:
                        raise self.unsupported(tr, "expression after `x^.method(...)`")
                return e
            if t == "expr" and isinstance(ch[0], Leaf) and ch[0].value in ("var", "ref"):
                raise self.unsupported(n, f"`{ch[0].value}` in expression position")
            left = self.expr(ch[0])
            for i in range(1, len(ch), 2):
                left = A.BinOp(sp, ch[i].value, left, self.expr(ch[i + 1]))
            return left
        if t == "factor":
            return A.UnaryOp(sp, ch[0].value, self.expr(ch[1]))
        if t == "power":
            return self.power(n)
        if t == "comparison":
            left = self.expr(ch[0])
            ops: list[str] = []
            comps: list[A.Expr] = []
            i = 1
            while i < len(ch):
                c = ch[i]
                if isinstance(c, Leaf):
                    op = c.value
                else:  # comp_op node: `not in` / `is not`
                    op = " ".join(l.value for l in c.leaves())
                if op not in COMPARISON_OPS:
                    raise self.unsupported(c, f"comparison `{op}`")
                ops.append(op)
                comps.append(self.expr(ch[i + 1]))
                i += 2
            return A.Compare(sp, left, ops, comps)
        if t == "not_test":
            return A.UnaryOp(sp, "not", self.expr(ch[1]))
        if t in ("and_test", "or_test"):
            return A.BoolOp(sp, ch[1].value, [self.expr(c) for c in ch[0::2]])
        if t in ("if_else_test", "test"):
            # body if test else orelse
            return A.IfExp(sp, self.expr(ch[2]), self.expr(ch[0]), self.expr(ch[4]))
        if t == "atom":
            return self.atom(n)
        if t == "lambdef":
            return self.lambdef(n)
        if t == "namedexpr_test":
            return self.walrus(ch[0], ch[2], sp)
        if t in ("testlist_star_expr", "exprlist", "testlist", "testlist_gexp"):
            return A.TupleLit(sp, [self.expr(c) for c in ch if not (isinstance(c, Leaf) and c.value == ",")])
        if t == "functype" and any(type_name(c) == "metaparams" for c in ch):
            # `comptime Kernel = def[w: Int](Int) thin -> Int where ...`: the kind of a generic function parameter
            # (`F: Kernel`); the bound function's own signature and `where` clause are checked where it is used
            return A.Name(sp, "m2v_generic_functype")
        raise self.unsupported(n, f"expression `{t}`")

    def leaf_expr(self, n: Leaf) -> A.Expr:
        sp = self.sp(n)
        tn = type_name(n)
        if tn == "NAME":
            if n.value == "True":
                return A.BoolLit(sp, True)
            if n.value == "False":
                return A.BoolLit(sp, False)
            if n.value == "None":
                return A.NoneLit(sp)
            return A.Name(sp, n.value)
        if tn == "NUMBER":
            v = n.value.replace("_", "").lower()
            if "j" in v and not v.startswith("0x"):
                raise self.unsupported(n, "imaginary literal")
            if any(c in v for c in ".e") and not v.startswith("0x"):
                return A.FloatLit(sp, v)
            return A.IntLit(sp, int(v, 0))
        if tn == "STRING":
            return self.string_expr([n], sp)
        raise self.unsupported(n, f"token `{n.value}`")

    def atom(self, n: NL) -> A.Expr:
        ch = n.children
        sp = self.sp(n)
        open_ = ch[0].value
        if open_ == "(":
            if len(ch) == 2:
                return A.TupleLit(sp, [])
            inner = ch[1]
            if type_name(inner) == "testlist_gexp":
                if any(type_name(c) in ("comp_for", "old_comp_for") for c in inner.children):
                    raise self.unsupported(n, "generator expression")
                return A.TupleLit(sp, [self.expr(c) for c in inner.children if not (isinstance(c, Leaf) and c.value == ",")])
            return self.expr(inner)
        if open_ == "[":
            if len(ch) == 2:
                return A.ListLit(sp, [])
            inner = ch[1]
            if type_name(inner) == "listmaker":
                fors = [c for c in inner.children if type_name(c) in ("comp_for", "old_comp_for")]
                if fors:
                    return self.listcomp(inner.children[0], fors[0], sp)
                return A.ListLit(sp, [self.expr(c) for c in inner.children if not (isinstance(c, Leaf) and c.value == ",")])
            return A.ListLit(sp, [self.expr(inner)])
        if open_ == "{":
            inner = ch[1] if len(ch) == 3 else None
            if inner is None:
                return A.InitList(sp, [], [])  # `{}`: the expected type's `T()` (for a Dict, the empty Dict)
            if type_name(inner) == "dictsetmaker" and any(isinstance(c, Leaf) and c.value == "=" for c in inner.children):
                # an initializer list with keyword arguments: `{count = 64}`, `{z = 4, "foo"}`
                items: list[list] = [[]]
                for c in inner.children:
                    if isinstance(c, Leaf) and c.value == ",":
                        items.append([])
                    else:
                        items[-1].append(c)
                args: list[A.Expr] = []
                kwargs: list[tuple[str, A.Expr]] = []
                for it in items:
                    if len(it) == 3 and isinstance(it[0], Leaf) and type_name(it[0]) == "NAME" \
                            and isinstance(it[1], Leaf) and it[1].value == "=":
                        kwargs.append((it[0].value, self.expr(it[2])))
                    elif len(it) == 1 and not kwargs:
                        args.append(self.expr(it[0]))
                    elif it:
                        raise self.unsupported(n, "initializer list item")
                return A.InitList(sp, args, kwargs)
            if inner is not None and type_name(inner) != "dictsetmaker":
                return A.SetLit(sp, [self.expr(inner)])
            if inner is not None and not any(isinstance(c, Leaf) and c.value in (":", "**") for c in inner.children) \
                    and not any(type_name(c) in ("comp_for", "old_comp_for") for c in inner.children):
                return A.SetLit(sp, [self.expr(c) for c in inner.children if not (isinstance(c, Leaf) and c.value == ",")])
            fors = [c for c in inner.children if type_name(c) in ("comp_for", "old_comp_for")] if inner is not None else []
            if inner is not None and fors and len(inner.children) == 4 and isinstance(inner.children[1], Leaf) \
                    and inner.children[1].value == ":":
                lc = self.listcomp(inner.children[2], fors[0], sp)
                if isinstance(lc, A.ListComp):
                    return A.DictComp(sp, self.expr(inner.children[0]), lc)
                return A.Comp(sp, "dict", self.expr(inner.children[0]), lc.elt, lc.clauses)
            if inner is not None and fors and len(inner.children) == 2:
                return A.Comp(sp, "set", None, self.expr(inner.children[0]), self.comp_clauses(fors[0]))
            if inner is not None and not fors \
                    and not any(isinstance(c, Leaf) and c.value == "**" for c in inner.children):
                items = [c for c in inner.children if not (isinstance(c, Leaf) and c.value == ",")]
                pairs = []
                k = 0
                while k < len(items):
                    if k + 2 >= len(items) or not (isinstance(items[k + 1], Leaf) and items[k + 1].value == ":"):
                        raise self.unsupported(n, "dict literal form")
                    pairs.append((self.expr(items[k]), self.expr(items[k + 2])))
                    k += 3
                return A.DictLit(sp, pairs)
            raise self.unsupported(n, "dict comprehension / empty braces")
        if open_ == "." and len(ch) == 3 and all(isinstance(c, Leaf) and c.value == "." for c in ch):
            return A.Ellipsis_(sp)
        if open_ == "." and len(ch) == 2 and isinstance(ch[1], Leaf) and ch[1].value in DTYPE_MEMBERS:
            # the implicit member reference `.int32` (Mojo infers the type from the context): every DType member
            # name; a DType where another type is expected is then a type error, never another member
            return A.Attribute(sp, A.Name(sp, "DType"), ch[1].value)
        if open_ == "." and len(ch) == 2 and isinstance(ch[1], Leaf) and type_name(ch[1]) == "NAME":
            return A.ImplicitMember(sp, ch[1].value)  # `.red`: a member of the type the context expects
        if type_name(ch[0]) == "STRING":
            return self.string_expr(ch, sp)
        raise self.unsupported(n, "atom")

    def string_expr(self, leaves: list, sp: Span) -> A.Expr:
        """Adjacent string literals concatenate. A t-string `t"a{e}b"` is `"a" + String(e) + "b"`: it prints,
        and converts with String(), to exactly that (observed, Mojo 1.2.0)."""
        parts: list = []
        for c in leaves:
            if "t" in c.value[: len(c.value) - len(c.value.lstrip("rRbBfFtTuU"))].lower():
                parts += self.tstring_parts(c)
            else:
                parts.append(self.string_value(c))
        out: Optional[A.Expr] = None
        lit = ""
        for p in parts + [None]:
            if isinstance(p, str):
                lit += p
                continue
            if lit or (p is None and out is None):
                out = A.StrLit(sp, lit) if out is None else A.BinOp(sp, "+", out, A.StrLit(sp, lit))
                lit = ""
            if p is not None:
                conv = A.Call(sp, A.Name(sp, "String"), [p])
                out = conv if out is None else A.BinOp(sp, "+", out, conv)
        assert out is not None
        return out

    def tstring_parts(self, n: NL) -> list:
        """A t-string token as literal pieces (str) and interpolated expressions (A.Expr), split by Python's f-string
        parser (same `{}` and `{{`/`}}` rules); each expression is then parsed as Mojo."""
        import ast as pyast
        v = n.value
        k = len(v) - len(v.lstrip("rRbBfFtTuU"))
        prefix = v[:k].lower()
        if "b" in prefix or "f" in prefix:
            raise self.unsupported(n, f"`{prefix}\"...\"` string literal")
        import re as _re
        # nested t-strings (`t"a {t"b {x}"}"`) are f-strings to Python's parser, and t-strings again below
        fsrc = prefix.replace("t", "f") + _re.sub(r'(?<![\w])[tT](["\'])', r'f\1', v[k:])
        try:
            js = pyast.parse(fsrc, mode="eval").body
        except SyntaxError:
            raise self.unsupported(n, "t-string form")
        if not isinstance(js, pyast.JoinedStr):
            return [pyast.literal_eval(fsrc)]
        out: list = []
        for piece in js.values:
            if isinstance(piece, pyast.Constant):
                out.append(piece.value)
                continue
            if not isinstance(piece, pyast.FormattedValue) or piece.conversion != -1 or piece.format_spec is not None:
                raise self.unsupported(n, "t-string conversion or format spec (`!r`, `:...`)")
            text = _re.sub(r'(?<![\w])f(["\'])', r't\1', pyast.get_source_segment(fsrc, piece.value))
            tree = parse_source(f"({text})\n", self.file)
            stmt = tree.children[0].children[0]
            out.append(self.expr(stmt))
        return out

    def string_value(self, n: NL) -> str:
        import ast as pyast
        v = n.value
        prefix = v[: len(v) - len(v.lstrip("rRbBfFtTuU"))].lower()
        if any(c in prefix for c in "fbt"):
            raise self.unsupported(n, f"`{prefix}\"...\"` string literal")
        try:
            out = pyast.literal_eval(v)
        except (ValueError, SyntaxError):
            raise self.unsupported(n, "string literal escape")
        if not isinstance(out, str):
            raise self.unsupported(n, "string literal")
        return out

    def comp_clauses(self, cf: NL) -> list[tuple[str, A.Expr, Optional[A.Expr]]]:
        """The clauses of `for v in it [if c ...] [for ...]` (one condition per clause, `if a if b` joined)."""
        out: list[tuple[str, A.Expr, Optional[A.Expr]]] = []
        node: Optional[NL] = cf
        while node is not None:
            ch = node.children
            if type_name(node) in ("comp_for", "old_comp_for"):
                if not (isinstance(ch[1], Leaf) and type_name(ch[1]) == "NAME"):
                    raise self.unsupported(node, "a comprehension clause whose target is not a name")
                out.append((ch[1].value, self.expr(ch[3]), None))
                node = ch[4] if len(ch) > 4 else None
            elif type_name(node) in ("comp_if", "old_comp_if"):
                c = self.expr(ch[1])
                v, it, old = out[-1]
                out[-1] = (v, it, c if old is None else A.BoolOp(self.sp(node), "and", [old, c]))
                node = ch[2] if len(ch) > 2 else None
            else:
                raise self.unsupported(node, "comprehension clause")
        return out

    def multi_clause(self, cf: NL) -> bool:
        ch = cf.children
        while len(ch) > 4 or (type_name(cf) in ("comp_if", "old_comp_if") and len(ch) > 2):
            tail = ch[4] if type_name(cf) in ("comp_for", "old_comp_for") else ch[2]
            if type_name(tail) in ("comp_for", "old_comp_for"):
                return True
            cf, ch = tail, tail.children
        return False

    def listcomp(self, elt: NL, cf: NL, sp: Span) -> A.Expr:
        if self.multi_clause(cf) or (len(cf.children) > 4 and len(cf.children[4].children) > 2):
            return A.Comp(sp, "list", None, self.expr(elt), self.comp_clauses(cf))
        ch = cf.children
        cond = None
        if len(ch) > 4:
            tail = ch[4]
            if type_name(tail) not in ("comp_if", "old_comp_if") or len(tail.children) != 2:
                raise self.unsupported(tail, "nested comprehension")
            cond = self.expr(tail.children[1])
        if type_name(ch[1]) == "exprlist":
            return self.tuple_listcomp(self.expr(elt), ch[1], self.expr(ch[3]), cond, sp)
        if not (isinstance(ch[1], Leaf) and type_name(ch[1]) == "NAME"):
            raise self.unsupported(cf, "comprehension target other than a name")
        return A.ListComp(sp, self.expr(elt), ch[1].value, self.expr(ch[3]), cond)

    def tuple_listcomp(self, elt: A.Expr, targets: NL, it: A.Expr, cond: Optional[A.Expr], sp: Span) -> A.ListComp:
        """`[e for i, x in enumerate(xs)]` is `[e' for k in range(len(xs))]` with i -> k and x -> xs[k];
        `[e for a, b in zip(xs, ys)]` ranges over `min(len(xs), len(ys))` with a -> xs[k], b -> ys[k]. The iterated
        collections must be names or field paths (evaluating them again is unobservable)."""
        names = [c.value for c in targets.children if isinstance(c, Leaf) and type_name(c) == "NAME"]
        path = lambda x: isinstance(x, A.Name) or (isinstance(x, A.Attribute) and path(x.value))  # noqa: E731
        if len(names) != 2 or not isinstance(it, A.Call) or not isinstance(it.func, A.Name) \
                or it.func.id not in ("enumerate", "zip") or len(it.args) != 2 - (it.func.id == "enumerate") \
                or it.kwargs or not all(path(a) for a in it.args):
            raise self.unsupported(targets, "comprehension target other than a name (two names over "
                                            "enumerate(xs) or zip(xs, ys) of named collections are supported)")
        self.comp_count = getattr(self, "comp_count", 0) + 1
        k = f"m2v_ci{self.comp_count}"
        kn = A.Name(sp, k)
        ln = lambda x: A.Call(sp, A.Name(sp, "len"), [x])  # noqa: E731
        if it.func.id == "enumerate":
            xs = it.args[0]
            mapping = {names[0]: kn, names[1]: A.Subscript(sp, xs, [kn])}
            n = ln(xs)
        else:
            mapping = {names[0]: A.Subscript(sp, it.args[0], [kn]), names[1]: A.Subscript(sp, it.args[1], [kn])}
            n = A.Call(sp, A.Name(sp, "min"), [ln(it.args[0]), ln(it.args[1])])
        e2 = A.subst_names(elt, mapping)
        c2 = A.subst_names(cond, mapping) if cond is not None else None
        if e2 is None or (cond is not None and c2 is None):
            raise self.unsupported(targets, "comprehension whose names are rebound inside it")
        return A.ListComp(sp, e2, k, A.Call(sp, A.Name(sp, "range"), [n]), c2)

    def power(self, n: NL) -> A.Expr:
        ch = n.children
        sp = self.sp(n)
        if isinstance(ch[0], Leaf) and type_name(ch[0]) == "AWAIT":
            rest = Node(n.type, [c.clone() for c in ch[1:]]) if len(ch) > 2 else ch[1]
            return A.Await(sp, self.expr(rest))
        # `a ** b` appears as power(base, '**', exponent)
        if len(ch) >= 3 and isinstance(ch[-2], Leaf) and ch[-2].value == "**":
            base = Node(n.type, [c.clone() for c in ch[:-2]]) if len(ch) > 3 else ch[0]
            return A.BinOp(sp, "**", self.expr(base), self.expr(ch[-1]))
        e = self.expr(ch[0])
        for tr in ch[1:]:
            if type_name(tr) != "trailer":
                raise self.unsupported(tr, "expression trailer")
            k = tr.children[0].value
            if k == ".":
                e = A.Attribute(sp, e, tr.children[1].value)
            elif k == "(":
                args, kwargs = self.call_args(tr)
                if isinstance(e, A.Subscript) and isinstance(e.value, (A.Name, A.Attribute)) and not isinstance(e.value, A.Call):
                    # `f[T](x)`: compile-time params
                    params = [A.KwArg(e.span, e.kw, e.index[0])] if e.kw is not None and len(e.index) == 1 \
                        and not isinstance(e.index[0], A.Slice) else e.index  # `f[name=v](...)`
                    e = A.Call(sp, e.value, args, kwargs, params=params)
                else:
                    e = A.Call(sp, e, args, kwargs)
            elif k == "[":
                inner = tr.children[1]
                if isinstance(inner, Leaf) and inner.value == "]":
                    e = A.Subscript(sp, e, [])  # `p[]`: dereference
                    continue
                if type_name(inner) == "subscript" or (isinstance(inner, Leaf) and inner.value == ":"):
                    kw, item = self.subscript_item(inner)
                    e = A.Subscript(sp, e, [item], kw)
                    continue
                parts = [c for c in inner.children if not (isinstance(c, Leaf) and c.value == ",")] \
                    if type_name(inner) == "subscriptlist" else [inner]
                items: list[A.Expr] = []
                for p in parts:
                    if type_name(p) == "subscript":
                        kw, item = self.subscript_item(p)
                        if kw is None or isinstance(item, A.Slice):
                            raise self.unsupported(inner, "multi-dimensional slicing")
                        items.append(A.KwArg(self.sp(p), kw, item))  # `f[4, unroll_factor=2]`
                    else:
                        items.append(self.expr(p))
                e = A.Subscript(sp, e, items)
            else:
                raise self.unsupported(tr, "trailer")
        return e

    def subscript_item(self, n: NL) -> tuple[Optional[str], A.Expr]:
        """`[kw=]lo:hi`, `kw=i` or `lo:hi` (a missing bound is None; steps are rejected)."""
        ch = list(n.children) if type_name(n) == "subscript" else [n]
        kw = None
        if len(ch) >= 3 and type_name(ch[0]) == "NAME" and isinstance(ch[1], Leaf) and ch[1].value == "=":
            kw = ch[0].value
            ch = ch[2:]
        step, stepped = None, False
        if ch and type_name(ch[-1]) == "sliceop":
            op = ch.pop()
            stepped = True
            step = self.expr(op.children[1]) if len(op.children) > 1 else None
        colons = [i for i, c in enumerate(ch) if isinstance(c, Leaf) and c.value == ":"]
        if len(colons) > 1:
            raise self.unsupported(n, "slice form")
        if not colons:
            if len(ch) != 1 or stepped:
                raise self.unsupported(n, "subscript form")
            return kw, self.expr(ch[0])
        i = colons[0]
        lo = self.expr(ch[0]) if i == 1 else None
        hi = self.expr(ch[i + 1]) if i + 1 < len(ch) else None
        return kw, A.Slice(self.sp(n), lo, hi, step, stepped)

    def call_args(self, tr: NL) -> tuple[list[A.Expr], list[tuple[str, A.Expr]]]:
        if len(tr.children) == 2:
            return [], []
        inner = tr.children[1]
        parts = [c for c in inner.children if not (isinstance(c, Leaf) and c.value == ",")] \
            if type_name(inner) == "arglist" else [inner]
        args: list[A.Expr] = []
        kwargs: list[tuple[str, A.Expr]] = []
        for p in parts:
            if type_name(p) == "argument":
                pc = p.children
                if len(pc) == 3 and isinstance(pc[1], Leaf) and pc[1].value == "=":
                    kwargs.append((pc[0].value, self.expr(pc[2])))
                    continue
                if any(type_name(c) in ("comp_for", "old_comp_for") for c in pc):
                    raise self.unsupported(p, "generator argument")
                if len(pc) == 3 and isinstance(pc[1], Leaf) and pc[1].value == ":=":
                    if kwargs:
                        raise self.unsupported(p, "positional argument after keyword argument")
                    args.append(self.walrus(pc[0], pc[2], self.sp(p)))  # `f(x := e)`
                    continue
                raise self.unsupported(p, "`*args`/`**kwargs` argument")
            if kwargs:
                raise self.unsupported(p, "positional argument after keyword argument")
            args.append(self.expr(p))
        return args, kwargs

    def walrus(self, target: NL, value: NL, sp: Span) -> A.NamedExpr:
        if isinstance(target, Leaf) and type_name(target) == "NAME":
            return A.NamedExpr(sp, target.value, self.expr(value))
        place = self.expr(target)
        if not isinstance(place, (A.Attribute, A.Subscript)):
            raise self.unsupported(target, "walrus target other than a name, field or element")
        return A.NamedExpr(sp, "", self.expr(value), place)

    def lambdef(self, n: NL) -> A.Lambda:
        ch = n.children
        if len(ch) > 2 and type_name(ch[1]) == "metaparams":
            # `lambda [T: Intable](x: T) -> Int: e`: a generic lambda (instantiated where it is called)
            mps = self.metaparams(ch[1])
            inner = self.lambdef(type(n)(n.type, [ch[0].clone()] + [c.clone() for c in ch[2:]]))
            return replace(inner, metaparams=mps)
        no_params = type_name(ch[1]) == "captures" or (isinstance(ch[1], Leaf) and ch[1].value == "->")
        if type_name(ch[1]) == "parameters" or no_params:
            # typed exec lambda: lambda (x: Int) {caps} -> R: body; `lambda -> R: body` and `lambda {caps}: body`
            # take no arguments
            params = [] if no_params else self.params(ch[1], False, [])[0]
            if any(p.convention not in ("read", "var", "mut") or p.default is not None for p in params):
                raise self.unsupported(ch[1], "lambda parameters must be plain arguments (read, var or mut)")
            ret = None
            caps = None
            lraises = False
            k = 1 if no_params else 2
            while not (isinstance(ch[k], Leaf) and ch[k].value == ":"):
                if isinstance(ch[k], Leaf) and ch[k].value == "raises":
                    lraises = True
                elif type_name(ch[k]) == "named_effect" and str(ch[k]).strip().startswith("abi("):
                    pass  # `abi("C")`: the calling convention for foreign callers; a call from Mojo is the same
                elif type_name(ch[k]) == "captures":
                    caps = self.captures(ch[k])
                elif isinstance(ch[k], Leaf) and ch[k].value == "->":
                    ret = self.typeref(ch[k + 1])
                    k += 1
                else:
                    raise self.unsupported(ch[k], "lambda signature element")
                k += 1
            return A.Lambda(self.sp(n), [(p.name, p.type) for p in params], self.expr(ch[k + 1]),
                            ret=ret, captures=caps, typed=True, convs=[p.convention for p in params], raises=lraises,
                            kinds=[p.kind for p in params])
        # lambda NAME(, NAME)* : test  (untyped, spec-only)
        params: list[tuple[str, Optional[A.TypeRef]]] = []
        colon = next(i for i, c in enumerate(ch) if isinstance(c, Leaf) and c.value == ":")
        for c in ch[1:colon]:
            if isinstance(c, Leaf) and type_name(c) == "NAME":
                params.append((c.value, None))
            elif isinstance(c, Leaf) and c.value == ",":
                continue
            elif type_name(c) == "varargslist":
                for cc in c.children:
                    if isinstance(cc, Leaf) and type_name(cc) == "NAME":
                        params.append((cc.value, None))
                    elif isinstance(cc, Leaf) and cc.value == ",":
                        continue
                    else:
                        raise self.unsupported(cc, "lambda parameter")
            else:
                raise self.unsupported(c, "typed lambda (exec closures are phase 3)")
        return A.Lambda(self.sp(n), params, self.expr(ch[colon + 1]))


def build_module(src: str, filename: str) -> A.Module:
    return Builder(filename).module(parse_source(src, filename))
