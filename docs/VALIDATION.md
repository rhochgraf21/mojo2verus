# Validation

If mojo2verus verifies a program, then on Mojo 1.2.0 and the pinned Verus, for inputs that satisfy `@requires`,
the binary Mojo builds satisfies the `@ensures` and never reaches behavior Mojo leaves undefined.

That claim has not been proved end to end. It depends on the parts below being right, and this page says how each
was checked.

## Layers of validation 

| Part | Risk | How it is checked |
|---|---|---|
| Verus, Z3, vstd | the verifier is unsound | trusted |
| The prelude (`src/mojo2verus/prelude.py`) | an operation's spec differs from its code | 392 functions and lemmas are verified against their Rust bodies. 67 are trusted (see below) |
| The stdlib models | a model does something Mojo's stdlib does not | each model is compared with `mojo run` by the differential tests |
| The translator | a construct is translated to something with a different meaning | regression tests, fuzzing, ported Verus tests, runtime spec checking |
| `mojo2verus` model of Mojo | Mojo behaves differently from what the translation assumes | probes of Mojo's behavior (`docs/semantics-facts.md`) and differential runs |

Mojo's own stdlib code is not verified. Proofs use the models.

## Validation Evidence 

`tests/qa/README.md` explains how to run each of the following:

| Check | What it does | Result |
|---|---|---|
| Runtime spec checking | runs verified functions in real Mojo on random valid inputs and evaluates each `@ensures` | 9,767 checks on 274 functions, 0 violations |
| Soundness oracle | Verus must fail to prove a wrong claim about each value a generated program prints | 2,059 wrong claims over 700 programs, all refuted |
| Vacuity | a `requires false` probe at every function and loop entry must fail | 2,067 probes, 0 vacuous |
| Mutation testing | mutants of verified code must be rejected | 75% killed. No survivor contradicts a proved property |
| Differential tests | every verified test program must print what `mojo run` prints | all match |
| Fuzzing | generated programs must behave the same in Mojo and in the compiled translation | 8,520 programs, 0 divergences |
| Verus's own tests, ported to Mojo | mojo2verus must reach Verus's verdict | 1,028 of 1,225 match. Each mismatch is recorded with its reason in `tests/verus_port` |

Permission types (`PCell`, `PPtr`, atomics) and ghost tokens are covered by hand-written tests only.
Nothing is claimed about floats.

## What is trusted

**Prelude functions without proofs.** 67 functions are `external_body`. 61 have no postcondition, so Verus assumes
nothing about their results: printing, error reporting, float operations, and a few string and bit operations whose
results are compared with Mojo by `tests/qa/conformance.py`. Two carry an assumption:

| Function | Assumption |
|---|---|
| `mojo_vec_len` | a List's length fits in an `Int` |
| `MString.byte_length` | a String's byte length fits in an `Int` |

**The ghost heap.** Untracked pointers are verified against a ghost heap whose 22 operations are `external_body`.
Their specifications are trusted to describe their bodies. `tests/pass/qa_heap_*` and `tests/fail/qa_heap_*` cover
them, including use after free, double free, uninitialized reads and out-of-bounds accesses.

**The m2v package.** `src/mojo2verus/mojo_lib/m2v` (about 1,000 lines of Mojo) implements vstd's cells, pointers and atomics.
The runtime spec checker tests it against the specs proofs rely on.

**The Mojo compiler.** Where Mojo 1.2 is known to compute something other than what the source says, the
translator refuses to rely on it. For example:

- `Span.reverse` misorders some lengths, so it is rejected.
- `for ... else` over `range` or another register-passable iterator can skip the `else`, so it is rejected.

**Your own assumptions.** `@trusted` functions and `assume(...)` statements are not verified. `check` lists
each one as `TRUSTED` and reports the file as `verified except trusted parts`.
