# Verus examples/ ported to Mojo

Source: `verus-lang/verus/examples/` — top level, `guide/`, `summer_school/`, `std_test/`,
`iterators/` (122 files, every one listed below). Each example verifies as a whole in Verus unless its
first line says `expect-failures` / `expand-errors` (then the port expects failures; the count is given when
the ported subset has a known number of `// FAILS`-style failures). `expect-warnings` files verify.

Port file: `examples/<path with / replaced by __>.mojo`. "partial" = the expressible functions are ported and
the rest is listed in the port's header comment. Gap ids (Gn) are explained at the end.

Not covered file-by-file (other example directories, all not portable): `state_machines/` (29 files,
state_machine!/tokenized_state_machine! macros), `resource/` (5, resource algebras / tracked tokens),
`cuckoo_hash_table/` (3, tracked permissions + atomics), `scache/` (1, state machines), `integer_ring/`
(3, `by(integer_ring)` needs Singular and has no DSL counterpart; one is marked ignore).

| example | status | notes | port | verdict match |
|---|---|---|---|---|
| adts.rs | partial | test_result omitted (no Result in Mojo); enums as Variant | examples/adts.mojo | yes (expect ok, got ok) |
| adts_eq.rs | ported |  | examples/adts_eq.mojo | yes (expect ok, got ok) |
| assert_by_compute.rs | not portable | assert ... by(compute) / compute_only has no Mojo DSL counterpart |  | — |
| assertions.rs | ported | expect-failures | examples/assertions.mojo | yes (expect fail, got fail 3) |
| assorted_demo.rs | ported | gcd_external inlined into the @trusted gcd body | examples/assorted_demo.mojo | NO (expect ok, got verus failure) — G1 (u64-typed @spec params called with `as int` args: rustc E0308) |
| atomic_increment.rs | partial | Phase 5e: increment_bad + call_increment_bad ported with `m2v.PAtomicU64`/`PermissionU64` (`wrapping_add(1)` -> `@wrapping` `+ 1`, spec `UInt64(e)`); increment_good, call_increment_good_sync, call_increment_good_inv omitted (atomic update specs `atomically`/`try_open_atomic_update!`/`atomically loop`, open-invariant credits) | examples/atomic_increment.mojo | yes (expect ok, got ok) |
| atomics.rs | not portable | `vstd::atomic_ghost` (`struct_with_invariants!`, `AtomicBool<_, Option<T>, _>`, `atomic_with_ghost!`); m2v models `vstd::atomic` PAtomic + AtomicInvariant only (the main body is commented out) |  | — |
| basic_failure.rs | ported | expect-failures | examples/basic_failure.mojo | yes (expect fail 3, got fail 3) |
| basic_lock1.rs | not portable | Phase 5e checked: the invariant key is a pair `(AtomicCellId, CellId)` (m2v keys are AtomicCellId or integers) and the token is a tuple `(PermissionBool, Option<PointsTo<T>>)` destructured and refilled with `tracked_swap` inside the opening (no Mojo token tuple / Option-of-token); generic `T` in PCell |  | — |
| basic_lock2.rs | not portable | `vstd::atomic_ghost` (`struct_with_invariants!`, `atomic_with_ghost!`, `tracked_swap` of an `Option<PointsTo<T>>`) |  | — |
| bitmap.rs | not portable | Seq<bool> views via Seq::new, get_bit64!/set_bit64! macros, =~= |  | — |
| bitvector_basic.rs | ported | bit_vector proof fns become lemmas proving their ensures by bit_vector | examples/bitvector_basic.mojo | NO (expect ok, got translate failure) — G2 (`|` in spec: "unsupported: expression or_expr") |
| bitvector_equivalence.rs | not portable | macros + `1u32 << (n+1)` with n+1 == 32 (Verus bit-vector shift semantics; a Mojo shift amount must be < width) |  | — |
| bitvector_garbage_collection.rs | not portable | Seq<Color> views via Seq::new, ghost Seq parameters |  | — |
| broadcast_proof.rs | not portable | broadcast proof/broadcast use/broadcast group, modules with closed specs |  | — |
| calc.rs | not portable | calc! macro and Seq literals |  | — |
| cells.rs | not portable | PCell + tracked PointsTo: expressible with `m2v.PCell`/`PointsTo` except the element type, a struct `X { i: u64 }` (`m2v.PCell` elements are integers and Bool only); PCell itself is covered by cell_lib/ |  | — |
| datatypes.rs | not portable | recursive enum List<A> with Box (no recursive Mojo Variant); reveal_with_fuel |  | — |
| debug.rs | ported | expect-failures; exec `z: int` param is Int | examples/debug.mojo | yes (expect fail 1, got fail 1) |
| debug_expand.rs | partial | expect-failures; Message-enum, hide, closed-module, reveal_with_fuel parts omitted | examples/debug_expand.mojo | yes (expect fail, got fail 5) |
| doubly_linked.rs | partial | uses `vstd::simple_pptr` (not raw pointers): m2v `PPtr`/`PtrPointsTo` + `@ghost` GhostState with a `TrackedMap`; V = u32; new/push_empty_case/push_back/pop_back/get ported; push_front/pop_front (`tracked_map_keys_in_place`), get_mut (`&mut` result), Iterator (`&'a` field) omitted (see file header) | examples/doubly_linked.mojo | NO (expect ok, got verus failure: rustc E0614/E0308) — G23; with G23 patched by hand in the emitted Rust it verifies (12 verified, 0 errors); also G24, G25 worked around |
| doubly_linked_xor.rs | not portable | `vstd::raw_ptr` pointers (`*mut`), ptr-to-int casts and xor of addresses (`with_addr`, `expose_provenance`) — no m2v counterpart |  | — |
| entry_api.rs | not portable | HashMap entry API |  | — |
| even_cell.rs | not portable | `LocalInvariant<CellId, PointsTo<u8>, EvenCell>` + `open_local_invariant!` (invariants have no Mojo counterpart); the PCell take/put inside is covered by cell_lib/ |  | — |
| exec_termination_example.rs | ported | invariant_except_break/loop ensures -> loop invariant/loop_ensures | examples/exec_termination_example.mojo | NO (expect ok, got verus failure) — G3 (spec twin of recursive exec fn: "could not prove termination") |
| extensionality.rs | not portable | =~= / assert_seqs_equal! / Map, ISet, IMap, subranges |  | — |
| external.rs | not portable | Ghost<int> exec parameter |  | — |
| float.rs | not portable | broadcast axioms about f64 (mojo2verus floats are opaque) |  | — |
| fun_ext.rs | not portable | spec_fn values and functional extensionality |  | — |
| generics.rs | ported | explicit type args on s_property (translator cannot infer them) | examples/generics.mojo | NO (expect ok, got translate failure) — G4 (reveal of generic opaque spec fn: `reveal(g)` emits bad Rust, `reveal(g[UInt8])` rejected); explicit type args needed (G5) |
| helping.rs | not portable | atomic update specs (`atomically (atomic_update)`, `try_open_atomic_update!`), ghost-var resources |  | — |
| imo_1988_6.rs | ported | proof fns returning values; lexicographic decreases | examples/imo_1988_6.mojo | NO (expect ok, got verus failure) — G11 (value-returning @proof fn with if/elif returns emits exec `unreached()`) |
| impl_basic.rs | ported |  | examples/impl_basic.mojo | NO (expect ok, got translate failure) — G12 (static method call on generic struct `TemplateCar[UInt64].template_new(5)`: "unknown name") |
| integers.rs | ported |  | examples/integers.mojo | NO (expect ok, got translate failure) — G13 (@proof fn returning nat literal: "returning int from a function declared to return nat") |
| invariants.rs | not portable | Phase 5e checked: needs namespaces 0 and 1 (`AtomicInvariant::new(k, v, ns)`; m2v always uses 0, so the nested opening of i and j fails), `AtomicInvariant::into_inner`, and `u32` tokens updated in proof blocks (`if inner == 1u32 { inner = 3u32; }`: a ghost condition in exec code) |  | — |
| logatom_lib.rs | not portable | logical atomicity |  | — |
| mergesort.rs | not portable | Multiset, Seq subranges, broadcast lemmas, Vec::split_off |  | — |
| modules.rs | not portable | modules with closed spec functions |  | — |
| multiset.rs | not portable | Multiset, seq!, sort_by |  | — |
| nevd_script.rs | ported |  | examples/nevd_script.mojo | NO (expect ok, got translate failure) — G14 (bitwise `&` on exec values in prove(by=bit_vector) inside an exec fn rejected: "`&` in a spec") |
| overflow.rs | not portable | vstd CheckedU32/CheckedU64 |  | — |
| playground.rs | ported |  | examples/playground.mojo | yes (expect ok, got ok) |
| power_of_2.rs | partial | shift lemmas (Verus `bv << 32` semantics) and fuel-based lemmas omitted | examples/power_of_2.mojo | yes (expect ok, got ok) |
| prelude.rs | not portable | seq! literal in a proof |  | — |
| proposal-rw2022.rs | ported |  | examples/proposal-rw2022.mojo | NO (expect ok, got verus failure) — G8 |
| quantifiers.rs | ported | alternative trigger groups reduced to the first group | examples/quantifiers.mojo | yes (expect ok, got ok) |
| recommends.rs | not portable | Seq drop_last, seq!, reveal_with_fuel, spec_affirm |  | — |
| recursion.rs | partial | reveal_with_fuel tests and the non-verus Rust main omitted | examples/recursion.mojo | NO (expect ok, got translate failure) — G6 |
| recursive_types.rs | not portable | recursive datatypes / positivity checking |  | — |
| rfmig_script.rs | partial | tracked State/PPtr permission exercises omitted | examples/rfmig_script.mojo | NO (expect ok, got translate failure) — G14 (also G8) |
| rw2022_script.rs | ported |  | examples/rw2022_script.mojo | NO (expect ok, got translate failure) — G14 (also G8) |
| rwlock_vstd.rs | not portable | `vstd::rwlock::RwLock` (not modeled by m2v; m2v has PAtomic + AtomicInvariant only) |  | — |
| set_from_vec.rs | not portable | Set view (to_set), set! literals |  | — |
| statements.rs | ported |  | examples/statements.mojo | yes (expect ok, got ok) |
| statics.rs | not portable | statics with atomic_ghost, PCell, tracked state |  | — |
| structural.rs | ported | generic Car<T> specialized to the two instances used | examples/structural.mojo | yes (expect ok, got ok) |
| syntax.rs | partial | large tour; modes/visibility/tracked/Ghost/choose/uninterp/broadcast/assume_specification parts omitted (see file header) | examples/syntax.mojo | NO (expect ok, got translate failure) — G14 (`x ^ x` by bit_vector in exec fn); List[T]() constructor also rejected (G19) |
| syntax_attr.rs | not portable | tests Verus's attribute-based syntax (#[verus_spec], proof! macros); the content is the syntax.rs tour |  | — |
| test.rs | ported |  | examples/test.mojo | yes (expect ok, got ok) |
| test_expand_errors.rs | partial | expand-errors; uninterpreted-fn, enum Foo, hide and fuel parts omitted | examples/test_expand_errors.mojo | NO (expect fail 13, got translate failure) — G20 (`^` on Bool rejected) |
| thread.rs | not portable | threads (vstd spawn) |  | — |
| trait_for_fn.rs | not portable | trait impl for spec_fn |  | — |
| traits.rs | not portable | generic trait T<A> with spec trait methods (Mojo traits have no type parameters) |  | — |
| trigger_loops.rs | not portable | marked `ignore` (expected rlimit timeouts); uninterp fns, choose |  | — |
| vectors.rs | partial | pop_test/push_test (uninterp fn) and the Rust main omitted | examples/vectors.mojo | NO (expect ok, got translate failure) — G9 |
| verified_vec.rs | not portable | ignored by Verus itself ("intending to deprecate PPtr"); the old `PPtr` API with `PPtr::alloc` / `from_usize` / `to_usize` pointer arithmetic, `PointsToRaw` splitting and `Dealloc` tokens — no m2v counterpart (m2v `PPtr` has one-slot allocations only) |  | — |
| guide/assert_by_compute.rs | not portable | by(compute) |  | — |
| guide/bst_map.rs | not portable | recursive Option<Box<Node>> tree with Map views |  | — |
| guide/bst_map_generic.rs | not portable | recursive Option<Box<Node>> tree with Map views |  | — |
| guide/bst_map_type_invariant.rs | not portable | recursive Option<Box<Node>> tree with Map views, type invariants |  | — |
| guide/calc.rs | not portable | calc! |  | — |
| guide/const.rs | partial | u8 consts as comptime; spec const / exec const with ensures / const fn / when_used_as_spec omitted | examples/guide__const.mojo | yes (expect ok, got ok) |
| guide/datatypes.rs | not portable | structs with int fields used in exec code, enums with nat/int payloads, `is`/`->`/`matches` on them |  | — |
| guide/equality.rs | ported |  | examples/guide__equality.mojo | yes (expect ok, got ok) |
| guide/exec_attr.rs | partial | attribute syntax rewritten in the Mojo DSL; Tracked/Ghost `with` functions omitted | examples/guide__exec_attr.mojo | NO (expect ok, got translate failure) — G6 (`range(n)` with UInt32 n: "range bounds must be Int") |
| guide/exec_spec_unverified.rs | not portable | exec_spec_unverified! macro |  | — |
| guide/exec_spec_verified.rs | not portable | exec_spec_verified! macro |  | — |
| guide/ext_equal.rs | not portable | =~= / =~~= on Seq/Set/spec_fn |  | — |
| guide/external_trait_specs.rs | not portable | external_trait_specification |  | — |
| guide/getting_started.rs | ported |  | examples/guide__getting_started.mojo | yes (expect ok, got ok) |
| guide/higher_order_fns.rs | ported | expect-failures; modules X/Y/Z as name prefixes, explicit vec_map type args | examples/guide__higher_order_fns.mojo | yes (expect fail 1, got fail 1) — matches only by coincidence: the expected failure (X: f(50) without f.requires) is NOT reported (G21, unsound), while a spurious failure is (G22: captured value unknown inside closure body) |
| guide/integers.rs | ported | spec let-blocks inlined | examples/guide__integers.mojo | yes (expect ok, got ok) |
| guide/interior_mutability.rs | partial | InvCell memoization omitted | examples/guide__interior_mutability.mojo | NO (expect ok, got verus failure) — G7 (@spec fn returning UInt64 literal emits `2int` for u64: E0308) |
| guide/invariants.rs | partial | CheckedU64 omitted; the Seq-subrange bank functions (`sum`, `always_non_negative`, `non_negative(&[i64])`) are a second partial port, examples/guide__invariants__bank.mojo (`&[i64]` -> `Span[Int64, _]`; NO: translate failure "unsupported type `Span[Int64, _]`", missing feature) | examples/guide__invariants.mojo | NO (expect ok, got verus failure) — G8 (nat @spec fn with if/elif/return chain: "`if` and `else` have incompatible types") |
| guide/iterators.rs | partial | custom prophetic iterators omitted; client loops iterate the List/range directly | examples/guide__iterators.mojo | NO (expect ok, got translate failure) — G6 |
| guide/lib_examples.rs | partial | only the Vec examples | examples/guide__lib_examples.mojo | yes (expect ok, got ok) |
| guide/logatom.rs | not portable | logical atomicity |  | — |
| guide/matches.rs | ported |  | examples/guide__matches.mojo | yes (expect ok, got ok) |
| guide/modes.rs | partial | expect-warnings (verifies); closed-module and private-field parts omitted | examples/guide__modes.mojo | yes (expect ok, got ok) |
| guide/nonlinear_bitvec.rs | ported |  | examples/guide__nonlinear_bitvec.mojo | NO (expect ok, got translate failure) — G2 |
| guide/opaque.rs | not portable | file body is entirely commented out (no code to port) |  | — |
| guide/overflow.rs | partial | compute_sum_runtime_check (checked_add) omitted | examples/guide__overflow.mojo | yes (expect ok, got ok) |
| guide/pervasive_example.rs | not portable | seq! literal |  | — |
| guide/quants.rs | partial | expect-warnings (verifies); Seq ops, choose, uninterp-fn parts omitted | examples/guide__quants.mojo | NO (expect ok, got translate failure) — G9 (List indexed by UInt: "index must be Int, got UInt") |
| guide/recursion.rs | partial | fuel tests, decreases_to!, proof-in-spec and via omitted | examples/guide__recursion.mojo | NO (expect ok, got translate failure) — G6; also G8 (ackermann) |
| guide/references.rs | ported |  | examples/guide__references.mojo | NO (expect ok, got translate failure) — G10 (old() in a function body: "old() is only meaningful in @ensures") |
| guide/requires_ensures.rs | ported |  | examples/guide__requires_ensures.mojo | yes (expect ok, got ok) |
| guide/requires_ensures_edit.rs | ported | only uncommented anchors | examples/guide__requires_ensures_edit.mojo | yes (expect ok, got ok) |
| guide/strings.rs | partial | only literal_eq/str_view; char/subrange/substring_ascii omitted | examples/guide__strings.mojo | yes (expect ok, got ok) |
| guide/traits.rs | partial | Distance (spec/proof trait members) and Reducer (default_ensures) omitted | examples/guide__traits.mojo | yes (expect ok, got ok) |
| summer_school/chapter-1-22.rs | not portable | recursive Box<Tree> with Seq views, choose |  | — |
| summer_school/chapter-2-1.rs | ported |  | examples/summer_school__chapter-2-1.mojo | NO (expect ok, got verus failure) — G18 (nat binder emitted as `(x as int) as nat` in calls, so Verus cannot infer a trigger) |
| summer_school/chapter-2-2.rs | ported |  | examples/summer_school__chapter-2-2.mojo | yes (expect ok, got ok) |
| summer_school/chapter-2-3.rs | not portable | Multiset, Seq drop_last/map |  | — |
| summer_school/chapter-6-1.rs | not portable | state_machine! macros, IMap |  | — |
| std_test/chars_iterator.rs | ported | s.chars() -> s.codepoints() | examples/std_test__chars_iterator.mojo | NO (expect ok, got translate failure) — G15 ("String.codepoints is not modeled"; `for c in s.codepoints()` also "iterating over an expression") |
| std_test/num.rs | not portable | checked_* integer methods (none in Mojo) |  | — |
| std_test/option_test.rs | partial | expect_test (no Optional.expect) and ok_or_test (Result) omitted | examples/std_test__option_test.mojo | NO (expect ok, got verus failure) — G16 (Optional[Int32].or_else in a spec: if/else int vs i32 E0308) |
| std_test/rc_test.rs | not portable | Rc |  | — |
| std_test/result.rs | not portable | Result |  | — |
| std_test/template.rs | ported |  | examples/std_test__template.mojo | yes (expect ok, got ok) |
| std_test/vec_test.rs | ported |  | examples/std_test__vec_test.mojo | NO (expect ok, got translate failure) — G17 ("List.extend (phase 3)") |
| std_test/vecdeque_test.rs | not portable | VecDeque with seq! view assertions (Mojo's Deque is not modeled by mojo2verus and has no Seq view) |  | — |
| iterators/from_iter.rs | not portable | FromIterator/IntoIterator trait specs |  | — |
| iterators/map_and_filter.rs | not portable | prophecy-based iterator adaptors |  | — |
| iterators/skip.rs | not portable | IteratorSpec trait implementation |  | — |
| iterators/slice_iter_mut.rs | not portable | prophecy, &mut slice iterator |  | — |

## mojo2verus gaps seen in these ports

Bug = the translator produces wrong Rust or wrong verdict for supported constructs; missing = construct not supported.

- G1 (bug) @spec fn with fixed-width (UInt64) params called from a spec context passes `(x as int)` args → rustc E0308 (assorted_demo).
- G2 (missing) bitwise `|` inside spec/prove expressions: "unsupported: expression or_expr" (bitvector_basic, guide/nonlinear_bitvec).
- G3 (bug) auto spec twin of a recursive exec fn (`@decreases(i)` on UInt64) gets an int domain and fails termination (exec_termination_example).
- G4 (missing/bug) `reveal` of a generic opaque spec fn: `reveal(g)` emits `reveal(g)` that rustc can't resolve; `reveal(g[UInt8])` rejected (generics).
- G5 (missing) inference of compile-time params from arguments like `S[B]` / `List[T]` + function arg; explicit `f[...]` needed (generics, guide/higher_order_fns).
- G6 (missing) `for i in range(n)` with non-`Int` bound (UInt32/UInt64): "range bounds must be Int" (recursion, guide/recursion, guide/exec_attr, guide/iterators).
- G7 (bug) `@spec def f() -> UInt64: return 2` emits `2int` for a u64 result (guide/interior_mutability).
- G8 (bug) nat-returning @spec fn with an if/elif/return chain (e.g. fib/fibo/ackermann) emits `if .. {0int} else ..(nat)` → E0308 (guide/invariants, *_script, proposal-rw2022, guide/recursion).
- G9 (missing) indexing a List with a `UInt` (usize) value: "index must be Int, got UInt" (vectors, guide/quants).
- G10 (missing) `old(x)` in a function body (Verus `*old(a)` in asserts) (guide/references).
- G11 (bug) value-returning @proof fn whose if/elif branches all `return` gets an exec `unreached()` appended → "cannot call function unreached with mode exec" (imo_1988_6).
- G12 (bug) static method call on an instantiated generic struct `TemplateCar[UInt64].template_new(5)`: "unknown name `TemplateCar`" (impl_basic).
- G13 (bug) @proof fn returning a nat literal: "returning int from a function declared to return nat" (integers).
- G14 (bug) bitwise `&`/`^` on exec values inside `prove(..., by=bit_vector)` in an exec fn rejected with "`&` in a spec (use prove(..., by=bit_vector) on exec values)" — the message names the form actually used (nevd/rfmig/rw2022 scripts, syntax).
- G15 (missing) `String.codepoints()` (char iteration) not modeled; `for c in s.codepoints()` additionally "iterating over an expression" (std_test/chars_iterator).
- G16 (bug) `Optional[Int32].or_else(3)` in a Mojo `assert`/spec: if/else branches int vs i32 → E0308 (std_test/option_test).
- G17 (missing) `List.extend` ("phase 3") (std_test/vec_test).
- G18 (bug) quantifier over `nat` with the bound variable passed to a nat-param spec fn is emitted as `((x as int)) as nat`, which blocks Verus trigger inference ("Could not automatically infer triggers") (summer_school/chapter-2-1).
- G19 (missing) `List[T]()` constructor in exec code: "`List` has no compile-time parameters" (ports use `var v: List[T] = []` instead).
- G20 (missing) `^` (xor) on Bool in specs (test_expand_errors).
- G21 (bug, unsound) calling a `Some[def(UInt8) -> UInt8]` argument with no `f.requires(50)` precondition is not flagged (guide/higher_order_fns, module X).
- G22 (bug) a nested closure capturing an immutable local does not know the captured value (`prove(x == 20)` fails inside `def f() {x}` with x = 20) (guide/higher_order_fns).
- G23 (bug) a struct-typed `mut` argument passed whole to a `@spec` function/method: in `@ensures` it is emitted as `f((*(*final(self))))` (one deref too many, E0614) and in body proofs `old(self)` is passed without a deref (`f(old(self))`, E0308 `&mut T` vs `T`) (doubly_linked: `self.well_formed()` / `old(self).well_formed_node(i)` / `self.view_at(i)` in `mut self` methods).
- G24 (missing) a `@spec` function returning `Optional[T]` cannot `return None` ("`None` needs an Optional context"); `Optional[PPtr[Node]](None)` -> "Optional[T] needs a type name"; a `comptime` alias for `PPtr[Node]` -> "not a supported comptime integer expression" (doubly_linked `prev_of`/`next_of`, restated as Bool predicates).
- G25 (missing) no spec `Seq::new(n, |i| f(i))`: a list comprehension in a `@spec` is rejected ("comprehension in a spec") and `map(xs, f)` has no index (doubly_linked `view()`, restated element-wise as `view_at(i)`). Related: a `@ghost` struct cannot be passed to a `@spec` function ("passing a token in a spec"), so specs over the ghost state must be methods of the owning struct.
