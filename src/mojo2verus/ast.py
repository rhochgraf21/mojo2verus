"""Translator-internal AST for the supported Mojo subset.

Every node carries the Mojo span it came from so diagnostics can point back at Mojo source.
"""

from __future__ import annotations

from dataclasses import dataclass, field
from typing import Optional, Union

from .parse import Span


# ---------------------------------------------------------------- types

@dataclass
class TypeRef:
    """A Mojo type expression, e.g. `Int`, `List[Int]`, `Optional[Point]`.

    Function types `def(Int, Bool) -> Int` have name "def", args = parameter types, `ret` = result.
    Trait compositions `A & B` have name "&" and args = the parts.
    """
    name: str
    args: list["TypeRef"] = field(default_factory=list)
    span: Optional[Span] = None
    ret: Optional["TypeRef"] = None
    thin: bool = False
    expr: Optional["Expr"] = None  # name "<expr>": a parameter expression (`n + 1`); "type_of": `type_of(x)`
    margs: list["TypeRef"] = field(default_factory=list)  # `S[a].M[b]`: the member's own arguments (b)
    raises: bool = False  # a function type's `raises [E]` effect
    raises_type: Optional["TypeRef"] = None

    def __str__(self) -> str:
        if not self.args:
            return self.name
        return f"{self.name}[{', '.join(map(str, self.args))}]"


# ---------------------------------------------------------------- expressions

@dataclass
class Expr:
    span: Span


@dataclass
class Name(Expr):
    id: str


@dataclass
class IntLit(Expr):
    value: int


@dataclass
class BoolLit(Expr):
    value: bool


@dataclass
class NoneLit(Expr):
    pass


@dataclass
class StrLit(Expr):
    value: str


@dataclass
class BinOp(Expr):
    op: str  # Mojo spelling: + - * // % / ** << >> & | ^
    left: Expr
    right: Expr


@dataclass
class UnaryOp(Expr):
    op: str  # - + ~ not
    operand: Expr


@dataclass
class BoolOp(Expr):
    op: str  # and / or
    values: list[Expr]


@dataclass
class Compare(Expr):
    """Chained comparison: left op0 c0 op1 c1 ..."""
    left: Expr
    ops: list[str]  # < <= > >= == != in "not in" is "is not"
    comparators: list[Expr]


@dataclass
class Call(Expr):
    func: Expr
    args: list[Expr]
    kwargs: list[tuple[str, Expr]] = field(default_factory=list)
    params: list[Expr] = field(default_factory=list)  # compile-time `f[...]` args


@dataclass
class Attribute(Expr):
    value: Expr
    attr: str


@dataclass
class Subscript(Expr):
    value: Expr
    index: list[Expr]
    kw: Optional[str] = None  # `s[byte=i]`


@dataclass
class Slice(Expr):
    """`a:b` or `a:b:c` inside a subscript (any part may be omitted)."""
    lo: Optional[Expr]
    hi: Optional[Expr]
    step: Optional[Expr] = None
    stepped: bool = False  # a second `:` was written (Mojo then selects a StridedSlice)


@dataclass
class IfExp(Expr):
    test: Expr
    body: Expr
    orelse: Expr


@dataclass
class FloatLit(Expr):
    """A float literal, kept as written (Mojo rounds it to the target type like Rust does)."""
    text: str


@dataclass
class KwArg(Expr):
    """`name=value` inside compile-time brackets: `vectorize[4, unroll_factor=2]`."""
    name: str
    value: Expr


@dataclass
class Await(Expr):
    """`await e` / `__await e`."""
    value: Expr


@dataclass
class Transfer(Expr):
    """`x^` ownership transfer."""
    value: Expr


@dataclass
class ListLit(Expr):
    elts: list[Expr]


@dataclass
class DictLit(Expr):
    """`{k: v, ...}`."""
    pairs: list[tuple[Expr, Expr]]


@dataclass
class Comp(Expr):
    """An executable comprehension with several clauses, or a set / dict comprehension:
    `[elt for v1 in it1 if c1 for v2 in it2 ...]`, `{elt for ...}`, `{key: elt for ...}` (kind list / set / dict).
    Each clause is (variable, iterable, condition or None)."""
    kind: str
    key: Optional[Expr]
    elt: Expr
    clauses: list[tuple[str, Expr, Optional[Expr]]]


@dataclass
class DictComp(Expr):
    """`{key: elt for var in iter if cond}` (spec code: a Map)."""
    key: Expr
    comp: "ListComp"


@dataclass
class SetLit(Expr):
    """`{a, b}` (spec code only: a mathematical set)."""
    elts: list[Expr]


@dataclass
class InitList(Expr):
    """An initializer list `{a, k = b}` or `{}`: a call of the initializer of the type the context expects."""
    args: list[Expr]
    kwargs: list[tuple[str, Expr]]


@dataclass
class TupleLit(Expr):
    elts: list[Expr]


@dataclass
class Lambda(Expr):
    """Spec-only `lambda i: body` (untyped, for quantifiers) or a typed exec lambda."""
    params: list[tuple[str, Optional[TypeRef]]]
    body: Expr
    ret: Optional[TypeRef] = None
    captures: Optional[list[tuple[str, str]]] = None
    typed: bool = False
    convs: list[str] = field(default_factory=list)  # a typed lambda's parameter conventions (`var x`, `mut x`)
    metaparams: list["MetaParam"] = field(default_factory=list)  # `lambda [T: Intable](x: T) -> Int: ...`
    raises: bool = False  # `lambda (x: Int) raises -> Int: ...`
    kinds: list[str] = field(default_factory=list)  # parameter kinds (`*args`: variadic, `**kw`: kwvariadic)


@dataclass
class ListComp(Expr):
    """`[elt for var in iter if cond]`."""
    elt: Expr
    var: str
    iter: Expr
    cond: Optional[Expr]


@dataclass
class Ellipsis_(Expr):
    pass


@dataclass
class NamedExpr(Expr):
    """`(x := e)`: assigns `e` to the declared variable `x`; its value is the new value of `x`."""
    target: str
    value: Expr
    place: Optional["Expr"] = None  # `(p.x := e)` / `(xs[0] := e)`: a field or element target (target is "")


@dataclass
class ImplicitMember(Expr):
    """`.name`: the member `T.name` of the type `T` the context expects."""
    attr: str


# ---------------------------------------------------------------- statements

@dataclass
class Stmt:
    span: Span


@dataclass
class VarDecl(Stmt):
    name: str
    type: Optional[TypeRef]
    value: Optional[Expr]
    is_ref: bool = False  # `ref x = place`


@dataclass
class VarDeclTuple(Stmt):
    """`var a, b = e`."""
    names: list[str]
    value: Expr


@dataclass
class Assign(Stmt):
    target: Expr
    value: Expr


@dataclass
class AugAssign(Stmt):
    target: Expr
    op: str  # without '=': + - * // % ...
    value: Expr


@dataclass
class ExprStmt(Stmt):
    value: Expr


@dataclass
class Discard(Stmt):
    """`_ = expr`."""
    value: Expr


@dataclass
class If(Stmt):
    test: Expr
    body: list[Stmt]
    orelse: list[Stmt]


@dataclass
class LoopSpecs:
    invariants: list[Expr] = field(default_factory=list)
    ensures: list[Expr] = field(default_factory=list)
    decreases: list[Expr] = field(default_factory=list)


@dataclass
class While(Stmt):
    test: Expr
    body: list[Stmt]
    orelse: list[Stmt]
    specs: LoopSpecs = field(default_factory=LoopSpecs)


@dataclass
class For(Stmt):
    target: str
    iter: Expr
    body: list[Stmt]
    orelse: list[Stmt]
    specs: LoopSpecs = field(default_factory=LoopSpecs)
    target_kind: str = "plain"  # plain | var | ref
    targets: list[str] = field(default_factory=list)  # `for i, x in ...`: the names (target is then "")


@dataclass
class NestedDef(Stmt):
    func: "FuncDef"


@dataclass
class ComptimeFor(Stmt):
    target: str
    iter: Expr
    body: list[Stmt]


@dataclass
class ComptimeIf(Stmt):
    test: Expr
    body: list[Stmt]
    orelse: list[Stmt]


@dataclass
class ComptimeAssert(Stmt):
    cond: Expr
    msg: Optional[str]


@dataclass
class ComptimeLocal(Stmt):
    name: str
    value: Expr
    type: Optional["TypeRef"] = None
    params: list["MetaParam"] = field(default_factory=list)  # a parametric alias


@dataclass
class Pattern:
    """Literal (`value`), wildcard (`kind == "_"`), capture name, or enum case `.Some(v)` / `.None`."""
    kind: str  # literal | wild | name | case | struct
    value: Optional[Expr] = None  # struct: the struct type expression
    name: str = ""
    binders: list[str] = field(default_factory=list)
    fields: list[tuple[str, str, bool]] = field(default_factory=list)  # struct: (field, binder or "_", var)


@dataclass
class XPat:
    """A general pattern: wild `_`, bind `x` / `ref x` / `var x`, value (a literal), eq (`== e`), member (`.Red`,
    `.None`), case (`.Some(p)`), struct (`Point(x=p, ...)`), brace (`{p, q}`), tuple (`p, q` / `(p, q)`), list
    (`[p, *rest, q]`), as (`p as x`), or (`p | q`)."""
    kind: str
    expr: Optional[Expr] = None  # value / eq: the expression; struct: the type expression
    name: str = ""  # bind / as: the name; member / case: the member; list: the `*name` (or "")
    conv: str = ""  # bind: "" | "ref" | "var"
    subs: list["XPat"] = field(default_factory=list)
    fields: list[tuple[str, "XPat"]] = field(default_factory=list)
    star: int = -1  # list: the index of the `*name` element


@dataclass
class ComptimeMatch(Stmt):
    """`comptime match T:` with `case == X:` (a type or comptime value) and `case _:`: one case, chosen when
    translating."""
    subject: Expr
    cases: list[tuple["XPat", Optional[Expr], list[Stmt]]]


@dataclass
class XMatch(Stmt):
    """`match` with general patterns (compiled to conditions and bindings by the emitter)."""
    subject: Expr
    cases: list[tuple[XPat, Optional[Expr], list[Stmt]]]


@dataclass
class IfCase(Stmt):
    """`if case P = e: ... elif cond: ... elif case Q = f: ... else: ...` (pattern None: a plain condition)."""
    branches: list[tuple[Optional[XPat], Expr, list[Stmt]]]
    orelse: list[Stmt]


@dataclass
class WhileCase(Stmt):
    """`while case P = e: body`: evaluate e each iteration; stop when it does not match P."""
    pat: XPat
    subject: Expr
    body: list[Stmt]
    specs: "LoopSpecs" = field(default_factory=lambda: LoopSpecs())
    orelse: list[Stmt] = field(default_factory=list)  # runs once when the pattern stops matching (not after `break`)


@dataclass
class PatIf(Stmt):
    """Internal (emitter): `if subject matches pat [and guard]: bindings; body else: orelse`; a subject that is not
    a place is evaluated once, into a fresh variable, when the statement is reached."""
    pat: XPat
    subject: Expr
    guard: Optional[Expr]
    body: list[Stmt]
    orelse: list[Stmt]


@dataclass
class Match(Stmt):
    subject: Expr
    cases: list[tuple[list[Pattern], Optional[Expr], list[Stmt]]]  # (alternatives, guard, body)


@dataclass
class With(Stmt):
    ctx_expr: Expr
    target: Optional[str]
    body: list[Stmt]


@dataclass
class Return(Stmt):
    value: Optional[Expr]


@dataclass
class Break(Stmt):
    pass


@dataclass
class Continue(Stmt):
    pass


@dataclass
class Pass(Stmt):
    pass


@dataclass
class Raise(Stmt):
    exc: Optional[Expr]


@dataclass
class Try(Stmt):
    body: list[Stmt]
    handler_name: Optional[str]
    handler: Optional[list[Stmt]]
    orelse: list[Stmt]
    finalbody: list[Stmt]


@dataclass
class SpecStmt(Stmt):
    """In-body spec statement: prove/assume/ghost/use_lemma/reveal."""
    kind: str
    args: list[Expr]
    kwargs: list[tuple[str, Expr]] = field(default_factory=list)
    target: Optional[str] = None  # for `var g = ghost(e)` / `g = ghost(e)`
    is_decl: bool = False


# ---------------------------------------------------------------- declarations

@dataclass
class Param:
    name: str
    convention: str  # read | mut | var | out | ref | deinit
    type: Optional[TypeRef]
    default: Optional[Expr]
    span: Span
    kind: str = "normal"  # normal | posonly | kwonly | variadic (`*values: T`)


@dataclass
class FuncSpecs:
    requires: list[Expr] = field(default_factory=list)
    ensures: list[Expr] = field(default_factory=list)
    ensures_err: list[Expr] = field(default_factory=list)
    raises_if: list[Expr] = field(default_factory=list)
    decreases: list[Expr] = field(default_factory=list)
    recommends: list[Expr] = field(default_factory=list)
    modifies: list[Expr] = field(default_factory=list)  # untracked memory: the only blocks the function may change
    invariants: list[Expr] = field(default_factory=list)  # @invariant on a vectorize/parallel body
    mode: str = "exec"  # exec | spec | proof
    flags: set[str] = field(default_factory=set)  # opaque nonlinear trusted partial wrapping
    rlimit: Optional[int] = None


@dataclass
class MetaParam:
    name: str
    kind: TypeRef  # trait bound / composition for type params, `Int`/`Bool` for values, `def(...)` for functions
    default: Optional[Expr]
    span: Span
    infer_only: bool = False  # before the `//` marker: never passed explicitly, always inferred from the arguments
    variadic: bool = False  # `*values: Int`: every remaining positional compile-time argument, as a tuple
    arg_index: Optional[int] = None  # a function-typed argument made a compile-time parameter: its position


@dataclass
class FuncDef:
    name: str
    params: list[Param]
    ret: Optional[TypeRef]
    raises: bool
    raises_type: Optional[TypeRef]
    body: list[Stmt]
    specs: FuncSpecs
    other_decorators: list[str]
    span: Span
    self_convention: Optional[str] = None  # set for methods
    is_static: bool = False
    metaparams: list[MetaParam] = field(default_factory=list)
    captures: Optional[list[tuple[str, str]]] = None  # nested defs: (convention, name)
    required: bool = False  # trait method declared with `...`
    is_async: bool = False  # `async def` / `__async def`
    where: list[Expr] = field(default_factory=list)  # `where` constraints on the compile-time parameters
    ret_ref: bool = False  # `-> ref[origin] T`: the result is a place (emit: a key function, `ref_fns`)
    self_type: Optional[TypeRef] = None  # a legacy explicit `self: Container[T]` (its parameters are inferred)


@dataclass
class FieldDecl:
    name: str
    type: TypeRef
    span: Span


@dataclass
class StructDef:
    name: str
    traits: list[TypeRef]
    fields: list[FieldDecl]
    methods: list[FuncDef]
    decorators: list[str]
    wf: list[Expr]
    span: Span
    metaparams: list[MetaParam] = field(default_factory=list)
    comptimes: list[tuple[str, Expr]] = field(default_factory=list)  # `comptime Element = Int`
    measure: Optional[Expr] = None  # `@measure(e)`: iterator termination measure
    trait_where: dict[str, Expr] = field(default_factory=dict)  # `Hashable where conforms_to(T, Hashable)`
    # parametric comptime members: `comptime SquareMatrixType[size: Int] = Matrix2D[Self.dtype, size, size]`
    param_comptimes: dict[str, tuple[list["MetaParam"], Expr]] = field(default_factory=dict)


@dataclass
class TraitDef:
    name: str
    parents: list[TypeRef]
    methods: list[FuncDef]
    span: Span
    comptimes: list["ComptimeDecl"] = field(default_factory=list)  # associated `comptime Unit: Copyable`


@dataclass
class Import:
    module: str
    names: list[tuple[str, Optional[str]]]  # (name, alias); empty => `import module`; ("*", None) => `import *`
    span: Span
    alias: Optional[str] = None  # `import a.b as c`


@dataclass
class ComptimeDecl:
    name: str
    type: Optional[TypeRef]
    value: Optional[Expr]  # None: a trait's associated-member requirement
    span: Span
    params: list["MetaParam"] = field(default_factory=list)  # `comptime AddOne[a: Int]: Int = a + 1`


Decl = Union[FuncDef, StructDef, TraitDef, Import, ComptimeDecl]


@dataclass
class Module:
    file: str
    decls: list[Decl]


def subst_names(e: Expr, mapping: dict[str, Expr]) -> Optional[Expr]:
    """`e` with each free occurrence of a mapped name replaced by its expression; None if a nested binder (a
    comprehension variable or lambda parameter) rebinds one of the names, where the replacement would be wrong."""
    import copy as _copy
    import dataclasses as _dc
    if isinstance(e, Name):
        return _copy.deepcopy(mapping[e.id]) if e.id in mapping else e
    if isinstance(e, ListComp) and e.var in mapping:
        return None
    if isinstance(e, Lambda) and any(p[0] in mapping for p in e.params):
        return None
    changes = {}
    for f in _dc.fields(e):
        v = getattr(e, f.name)
        if isinstance(v, Expr):
            r = subst_names(v, mapping)
            if r is None:
                return None
            changes[f.name] = r
        elif isinstance(v, list) and any(isinstance(x, (Expr, tuple)) for x in v):
            out = []
            for x in v:
                if isinstance(x, Expr):
                    r = subst_names(x, mapping)
                    if r is None:
                        return None
                    out.append(r)
                elif isinstance(x, tuple):
                    t = []
                    for y in x:
                        r = subst_names(y, mapping) if isinstance(y, Expr) else y
                        if r is None:
                            return None
                        t.append(r)
                    out.append(tuple(t))
                else:
                    out.append(x)
            changes[f.name] = out
    return _dc.replace(e, **changes) if changes else e


def transform(node, f, fs=None, ft=None):
    """Rebuild a tree of statements, expressions and type references bottom-up, replacing each expression `e` by
    `f(e)` (and each statement `s` by `fs(s)`) when that is not None. Nodes without changes are kept as they are."""
    import dataclasses as _dc
    if isinstance(node, list):
        out = [transform(x, f, fs, ft) for x in node]
        return out if any(a is not b for a, b in zip(out, node)) else node
    if isinstance(node, tuple):
        out = tuple(transform(x, f, fs, ft) for x in node)
        return out if any(a is not b for a, b in zip(out, node)) else node
    if isinstance(node, dict):
        out = {k: transform(v, f, fs, ft) for k, v in node.items()}
        return out if any(out[k] is not node[k] for k in node) else node
    if not _dc.is_dataclass(node) or isinstance(node, type) or not hasattr(node, "__dataclass_fields__"):
        return node
    changes = {}
    for fl in _dc.fields(node):
        v = getattr(node, fl.name)
        if isinstance(v, (list, tuple, dict)) or (_dc.is_dataclass(v) and not isinstance(v, type)):
            nv = transform(v, f, fs, ft)
            if nv is not v:
                changes[fl.name] = nv
    new = _dc.replace(node, **changes) if changes else node
    if isinstance(new, Expr):
        r = f(new)
        if r is not None:
            return r
    if fs is not None and isinstance(new, Stmt):
        r = fs(new)
        if r is not None:
            return r
    if ft is not None and isinstance(new, TypeRef):
        r = ft(new)
        if r is not None:
            return r
    return new
