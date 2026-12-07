"""Emit Verus Rust from the translator AST (plan §3–§11; phases 1–2).

Every emitted statement line carries a `// @m file:line:col` marker; `cli.py` uses these to map
Verus diagnostics back to Mojo.

Expression emission may need statements to run first (raising calls become a `match` that propagates the
error, P6). Those are queued on `Ctx.pre` and flushed by `Emitter.line` right before the statement that
needed them, which keeps Mojo's evaluation order.
"""

from __future__ import annotations

import copy
from dataclasses import replace
from typing import Optional

from . import apilog, ast as A
from .types import RType
from . import stdlib_names
from .emitter.common import (Binding, Ctx, FnSig, StructInfo, TokenInfo, TranslateError)
from .emitter.resolve import ResolveMixin
from .emitter.memory import MemoryMixin
from .emitter.signatures import SignaturesMixin
from .emitter.mono import MonoMixin
from .emitter.program import ProgramMixin
from .emitter.statements import StatementsMixin
from .emitter.loops import LoopsMixin
from .emitter.expressions import ExpressionsMixin
from .emitter.calls import CallsMixin
from .emitter.values import ValuesMixin

# re-exported for other modules
__all__ = ["Emitter", "emit_module", "TranslateError"]

class Emitter(ResolveMixin, MemoryMixin, SignaturesMixin, MonoMixin, ProgramMixin, StatementsMixin, LoopsMixin, ExpressionsMixin, CallsMixin, ValuesMixin):
    def __init__(self, module: A.Module, wrapping: bool = False):
        self.apihits = apilog.Hits()
        # ghost heaps of untracked memory (one per element type): what each function does to them directly, the
        # functions it calls, and (second pass) the closure, which gives its hidden heap parameters
        self.heap_direct: dict[str, dict[str, tuple[str, bool]]] = {}
        self.heap_edges: dict[str, set[str]] = {}
        self.heap_effects: dict[str, dict[str, tuple[str, bool]]] = {}
        self.import_of = {(al or n): d.module for d in module.decls if isinstance(d, A.Import) for n, al in d.names}
        self.m = module
        if any(isinstance(d, A.Import) and any(n == "StaticTuple" and al is None for n, al in d.names)
               and stdlib_names.resolve(d.module, "StaticTuple") == ("std.utils.static_tuple", "StaticTuple")
               for d in module.decls):
            # `StaticTuple[T, n]` is a fixed-size array of n values, indexed and assigned like `InlineArray[T, n]`
            # (std/utils/static_tuple.mojo): it is translated as that InlineArray
            module.decls = A.transform(
                module.decls, lambda e: A.Name(e.span, "InlineArray") if isinstance(e, A.Name) and e.id == "StaticTuple"
                else None, ft=lambda t: replace(t, name="InlineArray") if t.name == "StaticTuple" else None)
        self.wrapping_default = wrapping  # `check --wrapping`: every function as if @wrapping
        self.fns: dict[str, list[FnSig]] = {}
        self.structs: dict[str, StructInfo] = {}
        self.tokens: dict[str, TokenInfo] = {}
        self.m2v_imported = False
        self.unmodeled: dict[str, str] = {}  # imported names the translator does not model -> rejection message
        self.opaque_fns: dict[str, str] = {}  # opaque stdlib functions (Phase C) -> qualified name
        self.opaque_types: set[str] = set()  # opaque stdlib structs (Phase C, step 2)
        self.testing_names: set[str] = set()  # std.testing assertions imported (Phase D)
        self.owned_imported = False  # std.memory.OwnedPointer (represented by the value it owns)
        self.arc_imported = False  # std.memory.ArcPointer (a shared cell; opaque to proofs)
        self.math_consts: dict[str, str] = {}  # bound name -> the exact literal text (std.math constants)
        self.stringdict_imported = False  # std.collections.StringDict (the `**kwargs` type)
        self.sys_layout_names: set[str] = set()  # std.sys size_of / align_of
        self.raw_ref_fns: set[int] = set()
        self.lifted: dict[str, FnSig] = {}  # lifted closures by Rust name
        self.target_names: set[str] = set()  # comptime names of `CompilationTarget.current()`
        self.keyed_types: dict[str, RType] = {}  # Dicts and Sets keyed by structs (`emit_keyed`)
        self.key_eqs: dict[str, FnSig] = {}  # the key struct's `==`, as a function
        self.fn_name_queries: dict[str, str] = {}  # `get_function_name` / `get_linkage_name` imported
        self.param_lambdas = 0
        # function values (`def(...) thin -> R` stored, returned or reassigned): one enum per function type, a
        # variant per function used as a value, and a dispatcher (`m2v_fncall_<key>`)
        self.thin_fns: dict[str, tuple[list[RType], RType, Optional[RType]]] = {}
        self.thin_variants: dict[str, list[str]] = {}
        self.bitcast_fns: dict[int, bool] = {}  # ref-returning functions whose place is in untracked memory
        self.uses_reflect = False  # `reflect` imported from std.reflection (field reflection, `reflect_rewrite`)
        self.trivial_preds: dict[str, str] = {}  # std.traits IsTrivially* names imported (bound name -> predicate)
        self.decl_only_structs: dict[str, A.StructDef] = {}  # structs with custom copy/move initializers
        self.ref_fns: dict[tuple[Optional[str], str], tuple[A.FuncDef, A.Expr, bool]] = {}  # `-> ref[...]`
        self.ptr_ref_fns: set[tuple[str, str]] = set()  # methods returning `Pointer(to=self...)` (made ref methods)
        self.bit_names: set[str] = set()  # std.bit functions imported (Phase D)
        self.opaque_same_ret: dict[str, bool] = {}  # every overload of an opaque function has the same result type
        self.opaque_unusable: dict[str, list[str]] = {}  # opaque overloads left out, and why
        self._program_names: Optional[set[str]] = None
        self.inv_preds: dict[str, tuple[RType, RType]] = {}  # AtomicInvariant predicates (by spec function name)
        self.consts: dict[str, tuple[RType, int]] = {}
        self.lines: list[str] = []
        self.indent = 0
        self.cur: Optional[Ctx] = None
        self.cur_struct: Optional[str] = None
        self.tenv: dict[str, Binding] = {}
        self.generic_fns: dict[str, list[A.FuncDef]] = {}
        self.generic_structs: dict[str, A.StructDef] = {}
        self.traits: dict[str, A.TraitDef] = {}
        self.instances: dict[str, FnSig] = {}
        self.pending_fns: list[FnSig] = []
        self._transparent_busy: set = set()
        self._helpers: dict = {}
        self._fallback_cache: dict = {}  # per emitter: its entries refer to this emitter's queued functions
        self.pending_structs: list[str] = []
        self.twins: dict[tuple, Optional[tuple["FnSig", list[str]]]] = {}  # (owner, rust) -> (twin, lines) or None
        self.req_fns: dict[tuple, Optional[str]] = {}
        self.req_lines: list[list[str]] = []
        self.twin_busy: set[tuple] = set()
        self.type_aliases: dict[str, A.TypeRef] = {}
        # parametric comptime aliases: name -> (parameters, value expression)
        self.param_aliases: dict[str, tuple[list[A.MetaParam], A.Expr]] = {}
        self.array_consts: dict[str, tuple[RType, list[int]]] = {}
        self.str_consts: dict[str, str] = {}
        # module-level `comptime NAME [: T] = expr` with a value other than an integer: substituted at each use,
        # once it is known to be effect-free (it translates as a spec expression)
        self.expr_consts: dict[str, tuple[Optional[A.TypeRef], A.Expr]] = {}
        self.expr_consts_ok: dict[str, bool] = {}
        self.trait_aliases: dict[str, list[str]] = {}  # `comptime Permissive = ImplicitlyCopyable & Deinitable`
        self.variants: dict[str, tuple[RType, ...]] = {}  # generated enum name -> member types
        self.builtin_structs: list[str] = []
        self.str_lits: dict[bytes, str] = {}  # literal bytes -> generated constructor
        self.coros: dict[str, tuple[str, FnSig]] = {}
        self.coro_depth: dict[str, int] = {}
        self.keepalive: dict[str, set[str]] = {}  # coroutine/task id -> roots it holds by reference
        self.groups: dict[str, list[str]] = {}  # TaskGroup id -> its tasks, in creation order
        self.par_loops: dict[str, A.For] = {}  # group entry -> the parallel for-loop to run at the join
        self.runtime_names: set[str] = set()
        self.simd_fns: dict[str, str] = {}  # generated lane helpers (simd_rs.py)  # names imported from the private std.runtime._asyncrt  # pending coroutine id -> (deferred call, callee)
        self.dict_keys: list[str] = []  # key types of the ordered Dict/Set models to emit
        self.set_keys: list[str] = []



def emit_module(module: A.Module, wrapping: bool = False) -> str:
    fresh = copy.deepcopy(module)
    em = Emitter(module, wrapping)
    out = em.program()
    if em.heap_direct:
        # untracked memory: a second pass, now knowing which functions use which ghost heaps (transitively), so
        # each gets them as hidden parameters
        effects = Emitter.heap_closure(em.heap_direct, em.heap_edges)
        hits = em.apihits
        em = Emitter(fresh, wrapping)
        em.heap_effects = effects
        em.apihits = hits
        out = em.program()
    if apilog.LOG:
        # traits the program conforms to or bounds parameters with
        def trait_refs(x: object) -> None:
            if isinstance(x, A.StructDef):
                for t in x.traits:
                    em.apihits.add(em.api_name(t.name, None) if t.name not in em.traits else None, "precise")
                for md in x.methods:
                    trait_refs(md)
            if isinstance(x, (A.StructDef, A.FuncDef)):
                for mp in x.metaparams:
                    if mp.kind is not None:
                        for t in (mp.kind.args if mp.kind.name == "&" else [mp.kind]):
                            if t.name not in em.traits and em.api_name(t.name, None) is not None \
                                    and apilog._index().get(t.name, [("", "", "")])[0][2] == "trait":
                                em.apihits.add(em.api_name(t.name, None), "precise")
        for d_ in module.decls:
            trait_refs(d_)
    em.apihits.flush(module.file)
    return out
