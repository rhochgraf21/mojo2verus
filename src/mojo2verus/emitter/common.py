"""The emitter's shared definitions: Rust names, small value classes, the translation context, and helpers."""

from __future__ import annotations

import functools
import re
from dataclasses import dataclass, field, replace
from typing import Optional, Union

from .. import ast as A
from ..build import Unsupported
from ..parse import Span
from ..types import INT_TYPES, RType
RUST_KEYWORDS = {
    "as", "async", "await", "box", "break", "const", "continue", "crate", "dyn", "else", "enum", "extern",
    "false", "fn", "for", "if", "impl", "in", "let", "loop", "match", "mod", "move", "mut", "pub", "ref",
    "return", "static", "struct", "super", "trait", "true", "type", "unsafe", "use", "where", "while",
    "abstract", "become", "do", "final", "macro", "override", "priv", "typeof", "unsized", "virtual",
    "yield", "try", "gen", "union",
    # Verus
    "spec", "proof", "ghost", "tracked", "requires", "ensures", "invariant", "decreases", "recommends",
    "old", "forall", "exists", "choose", "int", "nat", "Seq", "Set", "Map", "assert", "assume", "reveal",
    "view", "implies", "trigger", "via", "when", "opens_invariants", "is", "has", "ret", "matches",
}
RESERVED_PREFIX = "m2v_"

# Names the translator resolves as builtins before it looks at user definitions (std types, the `print`/`abort`
# statements, spec keywords). A module-level definition with one of these names would be translated as the builtin,
# not as the user's code, so it is rejected. Other builtin functions (`len`, `min`, `max`, `abs`, `ord`, ...) and the
# spec helpers (`map`, `filter`, ...) are resolved after user functions, so a user definition takes precedence; a
# user-defined `range` makes `for ... in range(...)` an ordinary loop over its result.
BUILTIN_NAMES = {
    "abort",
    "Bool", "String", "StringSlice", "StaticString", "Codepoint", "List", "Dict", "Set", "Optional", "Variant",
    "Span", "SIMD", "Scalar", "Array", "InlineArray", "Error", "Float32", "Float64", "Int",
    "alloc", "dealloc", "materialize", "vectorize", "parallelize", "create_task", "TaskGroup", "_run",
    "loop_index", "loop_iter", "PointsTo", "PtrPointsTo",
    "old", "forall", "exists", "requires", "ghost", "prove", "assume", "invariant", "decreases",
    "loop_ensures", "use_lemma", "reveal", "reveal_with_fuel",
}


def rname(name: str) -> str:
    """Bijective-enough mangling of Mojo identifiers that collide with Rust/Verus words."""
    if len(name) >= 2 and name[0] == name[-1] == "`":
        inner = name[1:-1]  # a backquoted identifier (`import`): the name between the quotes
        return rname(inner) if inner.isidentifier() else "m2v_bq_" + inner.encode("utf-8").hex()
    if name in RUST_KEYWORDS or name.startswith(RESERVED_PREFIX):
        return f"{name}_m"
    return name


def const_rs(name: str) -> str:
    """A module-level comptime constant in Rust: prefixed, since a Rust `let` cannot shadow a constant (Mojo
    locals may reuse the name)."""
    return f"m2v_c_{name}"


def rust_str(s: str) -> str:
    out = ['"']
    for ch in s:
        if ch == "\\":
            out.append("\\\\")
        elif ch == '"':
            out.append('\\"')
        elif ch == "\n":
            out.append("\\n")
        elif ch == "\t":
            out.append("\\t")
        elif ch == "\r":
            out.append("\\r")
        elif ord(ch) < 0x20:
            out.append(f"\\u{{{ord(ch):x}}}")
        else:
            out.append(ch)
    out.append('"')
    return "".join(out)


class TranslateError(Unsupported):
    pass


def err(span: Span, msg: str) -> TranslateError:
    return TranslateError(span, msg)


class SpanViewUse(TranslateError):
    """A call of a function returning `Span(param)` used as a value (only Span contexts and `_ =` take it)."""


NEVER = RType("never")  # the error type of a function that does not raise (`raises Never`, an inferred `E`)


@dataclass(frozen=True)
class FloatConst:
    """The value of a float compile-time parameter (`value: Scalar[dtype]` given `Float64(2.2)`): the literal text
    and its type."""
    text: str
    type: "RType"


class TypedInt(int):
    """The value of an integer scalar compile-time parameter (`value: Scalar[dtype]` given `Int32(7)`): an int that
    keeps its fixed-width type, so arithmetic on it is that type's (wrapping or checked), not IntLiteral's."""
    type: "RType"

    def __new__(cls, v: int, t: "RType"):
        o = super().__new__(cls, v)
        o.type = t
        return o


@dataclass(frozen=True)
class SimdConst:
    """The value of a SIMD compile-time parameter (`values: SIMD[dtype, width]` given a comptime vector of
    literals): its executable code, made only of integer and Bool literals, and its type."""
    code: str
    type: "RType"


@dataclass(frozen=True)
class GenFnRef:
    """A generic function bound to a parameter whose kind is a generic function type (`F: Kernel`), instantiated
    where it is called (`F[4](x)`)."""
    name: str


@dataclass(frozen=True)
class StrConst:
    """The value of a `String` compile-time parameter (`def speak[msg: String = "woof"]()`)."""
    value: str


@dataclass(frozen=True)
class ReflectTypes:
    """`comptime types = reflect[T].field_types()`: the field types, indexable at compile time."""
    types: tuple


@dataclass(frozen=True)
class ReflectHandle:
    """`comptime h = reflect[T].field["name"]`: a reflected field; `h.T` is its type."""
    type: "RType"


@dataclass(frozen=True)
class LocalExprConst:
    """A local `comptime NAME = expr` whose value is not an integer or Bool: a key of `Emitter.expr_consts`."""
    key: str


# ------------------------------------------------------------------------- program-level info

@dataclass
class FnRef:
    """A function used as a compile-time value (passed to a `def(...)` parameter).

    `sig` is the callee; `caps` are the hidden capture arguments (closure conversion) as
    (convention, type, code-at-the-binding-site)."""
    sig: "FnSig"
    caps: list[tuple[str, RType, str]] = field(default_factory=list)
    key: str = ""


Binding = Union[RType, int, bool, FnRef, StrConst, FloatConst, SimdConst, GenFnRef]


def binding_key(b: Binding) -> str:
    if isinstance(b, RType) and b.kind == "never":
        return "Never"
    if isinstance(b, RType):
        return re.sub(r"[^0-9A-Za-z]+", "_", b.rust()).strip("_")
    if isinstance(b, bool):
        return "true" if b else "false"
    if isinstance(b, int):
        return f"n{b}" if b >= 0 else f"m{-b}"
    if isinstance(b, tuple):
        return "t" + "_".join(binding_key(x) for x in b) + "_e"  # a variadic parameter pack
    if isinstance(b, StrConst):
        return "s" + b.value.encode("utf-8").hex()
    if isinstance(b, FloatConst):
        return "f" + b.type.rust() + "_" + b.text.encode("utf-8").hex()
    if isinstance(b, SimdConst):
        return "v" + re.sub(r"[^0-9A-Za-z]+", "_", b.code).strip("_")
    if isinstance(b, GenFnRef):
        return "g" + b.name
    return b.key or b.sig.rust


@dataclass
class ParamInfo:
    name: str
    conv: str  # read | mut | var
    type: RType
    default: Optional[A.Expr] = None
    kind: str = "normal"  # normal | posonly | kwonly
    hidden: Optional[A.Expr] = None  # closure-conversion argument, supplied by the translator
    by_ref: bool = False  # declared `ref`: passed by reference even when the type is trivially copyable


@dataclass
class FnSig:
    name: str
    params: list[ParamInfo]
    ret: RType
    out_param: Optional[str]
    err: Optional[RType]  # error type for `raises` functions
    mode: str
    decl: A.FuncDef
    owner: Optional[str] = None  # struct name for methods
    is_init: bool = False
    rust: str = ""
    tenv: dict[str, Binding] = field(default_factory=dict)
    fn_params: dict[str, FnRef] = field(default_factory=dict)  # runtime params bound to functions
    extra_params: list[tuple[str, str, RType]] = field(default_factory=list)  # (rust name, conv, type)
    wrapping: bool = False  # inherited by lifted closures from the enclosing function
    is_async: bool = False
    outer_fns: dict[str, "Var"] = field(default_factory=dict)  # a lifted closure's view of sibling functions
    span_view: Optional[str] = None  # a function returning `Span(param)`: calls denote that span (not emitted)

    @property
    def raises(self) -> bool:
        return self.err is not None


@dataclass
class PreludeRaise:
    """A raising prelude function, for `raising_call` (which needs only the name and the error type)."""
    name: str
    err: RType


@dataclass
class StructInfo:
    name: str
    fields: list[tuple[str, RType]]
    fieldwise_init: bool
    copyable: bool
    implicitly_copyable: bool
    decl: A.StructDef
    methods: dict[str, list[FnSig]] = field(default_factory=dict)
    inits: list[FnSig] = field(default_factory=list)
    copy_ok: bool = False
    is_copy: bool = False  # Rust Copy
    tenv: dict[str, Binding] = field(default_factory=dict)
    traits: set[str] = field(default_factory=set)
    comptimes: dict[str, Binding] = field(default_factory=dict)  # `comptime Unit = Int`, `comptime N = 3`
    generic_methods: dict[str, list[A.FuncDef]] = field(default_factory=dict)
    opted_out: set[str] = field(default_factory=set)  # traits declared with a false `where` (`Movable where False`)


@dataclass
class TokenInfo:
    """A `@ghost` struct (Phase 5c): a Verus `tracked struct` whose fields are ghost values (or other tokens);
    Mojo enforces that it is moved, never copied (and, with `@explicit_destroy`, never dropped)."""
    name: str
    decl: A.StructDef
    fields: list[tuple[str, RType]] = field(default_factory=list)
    linear: bool = False


@dataclass
class SpanRec:
    """A Mojo `Span` (Phase 5b): a window `[off, off + len)` over its base variable (a List or Array variable, or a
    Span parameter's slice). `off`/`len` are immutable i64 codes; reads and writes act on the base directly, so
    aliasing spans and the list itself always agree."""
    base: str  # the Mojo name of the base variable
    off: str
    len: str
    mut: bool
    et: RType
    whole: bool = False  # the whole base (its view is the base's view)


@dataclass
class Var:
    rust: str
    type: RType
    conv: str = "local"  # local | read | mut | var | out | ghost | result | bound | loopvar | fnref | span
    mutable: bool = True
    fnref: Optional[FnRef] = None
    span: Optional[SpanRec] = None


@dataclass
class TryFrame:
    kind: str  # body | post | with
    err_var: str = ""
    label: str = ""
    err_type: Optional[RType] = None
    finally_: list[A.Stmt] = field(default_factory=list)
    loop_depth: int = 0


@dataclass
class DLive:
    """A live value whose destruction runs code: a local (or owned argument), or a field of `self` in a `deinit`
    method. `rust` is the place its destructor call moves out."""
    name: str
    rust: str
    type: RType
    depth: int
    field: bool = False


@dataclass
class LoopFrame:
    flag: Optional[str] = None
    index_var: Optional[str] = None
    label: str = ""


@dataclass
class InitState:
    struct: str
    fields: list[tuple[str, RType]]
    assigned: dict[str, str] = field(default_factory=dict)
    built: bool = False


@dataclass
class Ctx:
    sig: Optional[FnSig]
    mode: str  # exec | spec | proof
    scopes: list[dict[str, Var]] = field(default_factory=lambda: [{}])
    in_spec: bool = False
    spec_clause: str = ""  # requires | ensures | ensures_old | invariant | assert | decreases
    tmp: int = 0
    pre: list[tuple[str, Optional[Span]]] = field(default_factory=list)
    no_hoist: int = 0
    bv: int = 0  # > 0: spec values keep their fixed width (bitwise operators, by=bit_vector)
    try_stack: list[TryFrame] = field(default_factory=list)
    loop_stack: list[LoopFrame] = field(default_factory=list)
    exc_stack: list[str] = field(default_factory=list)
    frozen: set[str] = field(default_factory=set)
    ref_frozen: list[list[str]] = field(default_factory=lambda: [[]])  # per block: roots frozen by `ref` bindings
    ref_binds: list[list[tuple[str, str]]] = field(default_factory=lambda: [[]])  # per block: (binding, root it froze)
    placeref_roots: set[str] = field(default_factory=set)  # roots frozen only by mutable place aliases
    init: Optional[InitState] = None
    block_depth: int = 0
    cvals: list[dict[str, Union[int, bool]]] = field(default_factory=lambda: [{}])
    wrapping: bool = False  # @wrapping: Mojo's wrapping integer semantics in executable code
    wf_free_loops: bool = False  # @wf_free_loops: loops do not re-state the modified values' @wf (it may be broken inside)
    await_call: Optional[Span] = None  # the call being awaited right now (runs immediately)
    allow_coro: int = 0  # contexts where a coroutine value may appear (var binding, task creation)
    # coroutines/tasks created but not yet awaited/joined: id -> (exclusive roots, shared roots, what)
    pending: dict[str, tuple[set, set, str]] = field(default_factory=dict)
    run_now: int = 0  # joining: async calls run immediately
    freed: set[str] = field(default_factory=set)  # deallocated regions (any later use is rejected)
    # ASAP destruction (values whose type has a destructor): the live ones in declaration order, the statements
    # that run after the current block (scope depth, statements), and the scope depth of each enclosing loop body
    dlive: list["DLive"] = field(default_factory=list)
    dcont: list[tuple[int, list]] = field(default_factory=list)
    dloop: list[int] = field(default_factory=list)
    # untracked memory: the heaps this function owns (`main` creates them), and the effect key it records under
    heap_owned: set = field(default_factory=set)
    hkey: Optional[str] = None

    def lookup(self, name: str) -> Optional[Var]:
        for s in reversed(self.scopes):
            if name in s:
                return s[name]
        return None

    def declare(self, name: str, v: Var) -> None:
        self.scopes[-1][name] = v

    def cval(self, name: str) -> Optional[Union[int, bool]]:
        for s in reversed(self.cvals):
            if name in s:
                return s[name]
        return None

    def fresh(self, base: str) -> str:
        self.tmp += 1
        return f"{RESERVED_PREFIX}{base}{self.tmp}"


BIN_ARITH = {"+", "-", "*"}
# where `old(x)` (a `mut` argument's value at function entry) can be used
OLD_CLAUSES = ("ensures", "ensures_old", "assert", "invariant", "decreases")
BIN_BITS = {"&", "|", "^"}
PRELUDE_DIV = {"//": "floordiv", "%": "floormod", "/": "truncdiv"}


def rename_free(e: object, ren: dict[str, str]) -> object:
    """A copy of spec expression `e` with free variables renamed simultaneously (lambda binders shadow)."""
    if not ren:
        return e
    if isinstance(e, A.Name):
        return replace(e, id=ren[e.id]) if e.id in ren else e
    if isinstance(e, A.Lambda):
        bound = {n for n, _ in e.params}
        inner = {k: v for k, v in ren.items() if k not in bound}
        return replace(e, body=rename_free(e.body, inner))
    if isinstance(e, list):
        return [rename_free(x, ren) for x in e]
    if isinstance(e, tuple):
        return tuple(rename_free(x, ren) for x in e)
    if isinstance(e, A.Expr):
        return replace(e, **{k: rename_free(v, ren) for k, v in vars(e).items() if k != "span"})
    return e


def _strip_as_int(code: str) -> Optional[str]:
    """`(X as int)` -> `X` when the outer parentheses enclose exactly that cast."""
    if not (code.startswith("(") and code.endswith(" as int)")):
        return None
    inner = code[1:-len(" as int)")]
    depth = 0
    for c in inner:
        depth += c in "([{"
        depth -= c in ")]}"
        if depth < 0:
            return None
    return inner if depth == 0 else None


def _spec_wrap(t: RType) -> str:
    info = t.int_info
    return f"wrap_{'i' if info.signed else 'u'}{info.bits}"


_PURE_CALLS = {"len", "min", "max", "abs", "Int", "UInt", "Int8", "Int16", "Int32", "Int64", "Int128", "UInt8",
               "UInt16", "UInt32", "UInt64", "UInt128", "Bool"}


def _root_name(e: A.Expr) -> Optional[str]:
    while isinstance(e, (A.Attribute, A.Subscript)):
        e = e.value
    return e.id if isinstance(e, A.Name) else None


def _pure_reads(e: A.Expr, name: str) -> bool:
    """Whether `e` reads variable `name` and has no effects (only operators, names and pure builtins)."""
    found = False

    def walk(x) -> bool:
        nonlocal found
        if isinstance(x, A.Name):
            found = found or x.id == name
            return True
        if isinstance(x, A.Call):
            if not (isinstance(x.func, A.Name) and x.func.id in _PURE_CALLS) or x.kwargs or x.params:
                return False
            return all(walk(a) for a in x.args)
        if isinstance(x, (A.IntLit, A.BoolLit)):
            return True
        if isinstance(x, A.BinOp):
            return walk(x.left) and walk(x.right)
        if isinstance(x, A.UnaryOp):
            return walk(x.operand)
        if isinstance(x, A.Attribute):
            return walk(x.value)
        if isinstance(x, A.Subscript):
            return walk(x.value) and all(walk(i) for i in x.index)
        return False
    return walk(e) and found


@functools.lru_cache(maxsize=None)
def translator_names() -> frozenset:
    """A superset of the Mojo names the translator gives a meaning: every identifier-like string literal of its
    sources, plus the integer type names."""
    import glob
    import os
    out = set(INT_TYPES)
    for f in glob.glob(os.path.join(os.path.dirname(os.path.abspath(__file__)), "*.py")):
        out |= set(re.findall(r"""["']([A-Za-z_][A-Za-z_0-9]*)["']""", open(f, encoding="utf-8").read()))
    # prelude names the translator models only in some forms (the other forms stay opaque prelude functions, which
    # the handlers defer to), or that appear only as method or module names
    return frozenset(out - PARTIAL_PRELUDE)


PARTIAL_PRELUDE = frozenset({"sort", "bin", "oct", "chr", "index", "IntLiteral", "StringSpan"})


def user_defined(fns: dict, name: str) -> bool:
    """The program (not the opaque layer) defines `name`."""
    return any("m2v_opaque" not in g.decl.other_decorators for g in fns.get(name, []))
