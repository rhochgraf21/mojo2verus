# Validation: what "verified" means and what it rests on

A verified program gives this guarantee: on Mojo 1.2.0 and the pinned Verus, for inputs that satisfy `@requires`,
the binary Mojo builds never reaches behavior we treat as undefined, and its behavior satisfies the `@ensures`.
This page lists the evidence for that claim, layer by layer and construct by construct, and what remains
trusted. `tests/qa/README.md` describes each test tool; the numbers here are from their latest full runs.

## The four layers

| Layer | What could be wrong | Evidence | Confidence |
|---|---|---|---|
| Verus, Z3, vstd | an unsound verifier | published soundness argument, wide use; not formally proven | trusted (as in any Verus project) |
| the prelude (`src/mojo2verus/prelude.py`) | an operation's spec differs from its behavior | 392 functions and lemmas machine-checked against their Rust bodies; the 67 trusted functions are audited below (2 carry logical content), plus the ghost-heap operations (below) | high |
| the stdlib models | a model says something Mojo's stdlib does not do | Mojo's own stdlib code is never verified (Verus checks Rust, and the models are what proofs use); each model is checked against `mojo run` by diff tests, `conformance.py` (9 families) and the corpora | high where conformance-tested; medium for models only diff-tested |
| the translator (`src/mojo2verus/`, 13.4k lines) | a construct is translated to something with a different meaning, or its spec to a different spec | regression tests, Verus ports, fuzzing, the soundness oracle, runtime spec checking (below) | high where exercised; 85% of `emit.py` is exercised |
| our model of Mojo | Mojo behaves differently from what the translation assumes | 30 facts probes (`docs/semantics-facts.md`), differential runs, runtime spec checking in the real binary | medium-high: Mojo has no formal spec and its compiler is not always consistent (three issues found, all handled) |

## End-to-end soundness evidence

These checks test the claim itself ("verified implies true in the real binary"), not one part of it.

| Check | What it does | Latest result |
|---|---|---|
| runtime spec checking (`tests/qa/spec_check.py`) | runs every verified function in real Mojo (random inputs that satisfy `@requires`, and the program's own calls), evaluates each `@ensures` exactly | 274 of the 286 runnable functions with a postcondition decided on 8,354 inputs; **9,767 clause checks passed, 0 violations**; 249 checks undecidable by the evaluator (never counted as passed) |
| soundness oracle (`tests/qa/prove_fuzz.py`) | for each value a generated program prints, Verus must fail to prove "the value is something else" | 700 programs (200 of them with async, tasks and pointers): **2,059 wrong claims, all refuted, 0 unsound**; 1,713 informative (the true value was proved too); a planted prelude bug is detected (`--sabotage`) |
| vacuity (`tests/qa/vacuity.py`) | a `requires false` probe at every function and loop entry must fail | 593 programs, 2,067 probes, **0 vacuous** |
| mutation testing (`tests/qa/mutate.py`) | mutants of verified code must be rejected | 75% killed outside `main`; every survivor checked: none contradicts a proved property |
| Verus port verdicts (`tests/verus_port/README.md`) | the same verdict as Verus on its own tests (about 450 "must fail") | 1028/1225 match; every mismatch recorded with a reason |

The runtime spec checker covers what proofs are about: the m2v permission model (`PAtomic` `fetch_add`,
`PCell`, `PPtr` reads: a permission's ghost value is checked against the memory it describes), ghost tokens, raw
pointers (their initialized region), methods, constructors, generics, closures passed as arguments, Spans, SIMD,
Variants, Dicts, Strings. Not reached:
- 6 functions run with every clause about ghost-only state: the `TrackedMap` stack and the doubly linked list
- 1 function with an unbounded `forall` (it can only be refuted, never confirmed, by finite search)
- 1 function whose spec is an uninterpreted function tied to a `@trusted` one
- 1 function each: a float argument, an `AtomicInvariant` argument, a ghost struct with no constructor (only
  proofs use it), a `@trusted` function (outside the claim by definition)
- 2 non-terminating or resource-bound cases (`@partial`, deep recursion: outside what proofs claim)

## Fidelity evidence (does the translation mean what the program means)

| Check | Latest result |
|---|---|
| differential tests (`tests/diff`, pass tests with `main`) | every verified test program prints the same as `mojo run` |
| fuzzing, wrapping mode (`tests/qa/fuzz.py`) | 7,020 generated programs over 27 feature generators: 0 divergences after the fixes |
| fuzzing, strict mode (`--strict`) | 1,500 programs: 746 match, 749 stop at an overflow verification would reject, 5 rejected, **0 divergences** |
| translator coverage (`tests/qa/coverage.sh`) | statements executed by tests + ports + fuzz: `emit.py` 85% (tests 76%, ports 67%, fuzz 49%), `build.py` 82%; of the 1,050 statements not reached, 530 are rejection branches |

## Per construct

"Fuzz" counts generated programs that use the construct (full mix, 3,000 programs). "Spec check" says whether
the runtime spec checker exercises verified functions of that kind.

| Construct | Fidelity | Soundness | Notes |
|---|---|---|---|
| integers, wrapping and strict, casts, division, shifts | fuzz 2,684 + strict 1,000; diff tests | oracle (2,059 claims), spec check, ports | `MIN // -1` and IntLiteral folding found and fixed |
| control flow (`if`, loops, `break`, `for ... else`) | fuzz 1,768 | spec check, ports | Mojo miscompiles `for`-range-`else`: rejected |
| errors, `try`/`finally`, `raises` | fuzz 1,198 | spec check (`@raises_if`), ports | |
| structs, methods, constructors, traits, generics | fuzz 1,487 / 917 / 883 | spec check (methods, constructors, instantiations) | |
| Optional, Variant, `match` | fuzz 1,160 / 916 / 1,187 | spec check | Optional arithmetic gap found and fixed |
| Lists, Spans, comprehensions | fuzz 1,816 / 884 / 949 | spec check (Spans through windows of Lists) | index hoisting bug found and fixed |
| Dict, Set | fuzz 1,195 / 882 | spec check | String-keyed `items()` bug found and fixed |
| Strings | fuzz 1,539 | spec check | |
| SIMD | fuzz 1,232 | spec check | `~` on SIMD not supported (rejected) |
| closures, function arguments | fuzz 907 | spec check (module functions as arguments) | |
| async, tasks | fuzz 599 / 599 (round 4) + strict | oracle (200 programs), hand tests, ports | coroutine reborrow bug found and fixed |
| raw pointers | fuzz 607 (round 4) + strict | oracle, spec check (in-situ: initialized region) | |
| ghost tokens, PCell/PPtr/atomics | hand tests only | spec check (permissions bound to real memory), ports (46/46 atomics) | not fuzzed |
| floats | diff tests | opaque in proofs (nothing assumed) | |

## The trusted base

### Prelude items without proofs (`#[verifier::external_body]`)

Measured from the generated prelude: 67 functions outside the ghost heap. 2 carry logical content (a
postcondition Verus assumes):

| Item | Assumption | Justification | Checked by |
|---|---|---|---|
| `mojo_vec_len` | a List's length is its `len` as an `Int` (fits in 64 bits) | no allocation reaches 2^63 elements | every List test; spec check |
| `MString.byte_length` | a String's byte length is its `len` as an `Int` | same | String tests; spec check |

`MArc.m2v_copy` ensures `m2v_same`, an uninterpreted predicate nothing else defines, so it implies nothing beyond
itself (it lets a struct holding an ArcPointer state its copy field by field). 3 more have only preconditions,
which make them harder to call, never easier to prove things with: `mstr_cp_slice`, `m2v_cells_fmt`, `m2v_chr`.

The other 61 have no postcondition, so Verus assumes nothing about their results; they only produce output or
values proofs cannot see:
- printing: the integer, Bool, float, String, space and newline printers
- errors: the opaque `MojoError` (its constructors and printer), uncaught-error reporting, `mojo_abort`
- floats (opaque): negation, `pow`, `abs`, floor division, float-to-integer conversions, `atof`
- exact-but-opaque string and bit operations: `mstr_splitlines`, `m2v_radix`, `m2v_hex`, `m2v_bitop`,
  `m2v_cp_string`, `mstr_count_graphemes`; their results are checked against Mojo by `conformance.py`
  (families `text`, `radix`, `bitops`)
- the opaque-call markers (`mojo_opaque_unrun`, `m2v_opaque_default`) and `m2v_simd_width`

**Proved, no longer trusted:** `sort` on Lists of integers and Strings
(`mojo_sort_<int>`, `mojo_sort_str`: an insertion sort proved ordered and a permutation, with `bytes_lt`
transitivity proved for Strings), and `mstr_codepoints` / `mstr_codepoint_slices` (their count is `count_cp(s@)`).

### The ghost heap of untracked memory (trusted specifications of executable bodies)
Untracked memory (leaked allocations, pointers in structs, origin-erased pointers, bitcast views, `String.unsafe_ptr`)
runs on the run-time heap `m2v_heap` and verifies against a ghost heap `M2vHeap<T>` (one per element type; a map
from block ids to cells). Its 22 operations (`m2v_raw_alloc`, `adopt`, `dangling`, `offset`, `read`, `take`, `put`,
`assign`, `init`, `deinit`, `rd_le`, `wr_le`, `get_vec`, `get_str`, `get_strs`, `get`, `len`, `fill`, `fmt_span`,
`foreign`, `bytes`, `free`) and `M2vHeap::new` are `external_body`: their specifications are trusted to describe
their bodies. The facts they rest on:
- block ids are the run-time heap's indices; indices only grow, and a freed block's slot is emptied but never
  reused, so an id `fresh` in the ghost heap really is new
- `live` excludes ids `u64::MAX - 1` and `u64::MAX`, used by foreign and dangling pointers, so no access through
  them can be proved
- a cell's ghost value is `None` exactly when the run-time cell is empty; `take` empties it, `put`/`init`/`assign`
  fill it, `deinit` empties it, `free` removes the block
- a block's length never changes after allocation
- each operation's per-cell frame facts (the `forall` postconditions) follow from its first postcondition (the
  whole map after the operation); they are stated separately only to give the solver triggers

Creating a second heap of the same type is harmless: blocks are in the map of the heap that created them only, so
nothing can be proved about them through another. The frames the translator adds to functions (lengths kept, live
blocks and initialized cells kept, `@modifies`) are not trusted: they are postconditions and loop invariants that
Verus checks. Evidence: `tests/pass/qa_heap_*` verify and match Mojo; `tests/fail/qa_heap_*` (use after free, double
free, uninitialized read, out of bounds, dangling, a violated `@modifies`, an unconstrained frame, an unmet
inferred precondition) are refused.

### Trusted Mojo code
- `mojo_lib/m2v` (about 1,000 lines) implements vstd's cells, pointers and atomics in Mojo. The runtime spec
  checker tests its behavior against the specs proofs rely on: `PAtomic` operations, `PCell` put/take, `PPtr`
  reads. For example, `compare_exchange_weak` is implemented as the strong version; vstd's spec allows that.
- The Mojo compiler and standard library, as recorded in `docs/semantics-facts.md`. The known Mojo 1.2
  behaviors that affect what a binary computes are handled:
  - `Span.reverse` misorders some lengths: rejected
  - `for`-range-`else` is skipped when optimizing: rejected, also over register-passable user iterators (the same
    trigger, found while working out the cause)
  - `MIN // -1` is nondeterministic: an obligation
  - a List passed to a task is freed early unless it is used after the join (MOCO-771): rejected unless used

  The other four stop Mojo from producing a binary.

### User-level trust
`@trusted` functions (their bodies are not verified) and `assume(...)` statements are the program author's
assumptions; the translator emits them as `external_body` and `assume` and marks them `TRUSTED`.

## What would raise confidence further
- Fuzz the permission types (PCell, PPtr, atomics); async, tasks and pointers are fuzzed since round 4.
- Accept more everyday Mojo: see [COVERAGE.md](COVERAGE.md) for what is rejected today.
- Check loop invariants and `prove(...)` statements inside function bodies at runtime (only contracts are checked).
- A reference interpreter for the Mojo subset, for three-way differential testing (Mojo, the interpreter, the
  translation), and eventually a mechanized proof of the translation against it.
