# Validation

## Model

Mojo has no formal specification, so we model the behavior of the compiler as listed in [semantics-facts.md](semantics-facts.md).

Basic operations are defined in `src/mojo2verus/prelude.py`. Of these, 392 functions and lemmas are verified, and 67 are trusted.

Mojo's stdlib code is largely unverified. Proofs use models of the stdlib that are differential tested against `mojo run`.

## Tests

See `tests/qa/README.md` to run the tests.

### Differential tests

Translated mojo2verus should behave identically to the original program. To ensure correctness, we fuzz randomly generated programs and compare the execution of the original Mojo program to the translated Rust.

| Programs | Same output |
|---|---|
| Our test programs | 217 / 217 (9 only up to a call the translation can't run) |
| Randomly generated programs | 8,520 / 8,520 |

### Specs

Specs are proved about the Rust. We check that they also hold in Mojo. We run verified functions in Mojo on random inputs and evaluate `@ensures` on the result. There were 0 violations in 9,767 checks on our test programs.

### False claims

Bugs in mojo2verus could also make false things provable, so we try to prove some:

| Should be rejected | Result |
|---|---|
| False claims | 2,059 of 2,059 rejected |
| Verified programs with a small bug added | 75% rejected (the rest don't contradict anything proved) |
| `requires false` at function and loop entries | 2,999 of 3,003 rejected (the other 4 are in loops that never run or code Verus doesn't check) |

### Verus's tests

We ported 1,225 tests from the Verus test suite to Mojo. Of these, 1,040 get the same verdict as in Verus. Most of the rest use features we don't support yet, or generic code and invariants that mojo2verus checks differently. See `tests/verus_port` for more information.

### Not covered

`PCell`, `PPtr`, atomics and ghost tokens only have hand-written tests. Floats are opaque to proofs.

## Trusted code

We trust Verus, Z3, vstd and the Mojo compiler. We also trust:

- 67 `external_body` functions in the prelude.
- 22 ghost heap operations for untracked pointers (tests are in `tests/pass/qa_heap_*`, `tests/fail/qa_heap_*`)
- `src/mojo2verus/mojo_lib/m2v`, about 1,000 lines of Mojo

`@trusted` functions and `assume(...)` are not checked. `check` prints them as `TRUSTED`.
