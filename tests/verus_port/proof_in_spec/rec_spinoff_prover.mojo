# verus-test: proof_in_spec.rs::rec_spinoff_prover
# verus-expect: ok
# `proof { ... }` inside a spec fn body -> the proof statements (`prove`/`assume`/`use_lemma`) written directly
# in the `@spec` body before the `return` (the obvious DSL extension).
# `#[verifier::spinoff_prover]` (a solver-scheduling attribute) dropped.
@spec
@decreases(n)
def count(n: nat) -> nat:
    prove(True)
    if n == 0:
        return 0
    else:
        return count(n - 1)


@proof
def test():
    prove(count(0) == 0)
