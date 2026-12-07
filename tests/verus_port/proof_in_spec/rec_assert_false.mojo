# verus-test: proof_in_spec.rs::rec_assert_false
# verus-expect: fail 1
# `proof { ... }` inside a spec fn body -> the proof statements (`prove`/`assume`/`use_lemma`) written directly
# in the `@spec` body before the `return` (the obvious DSL extension).
@spec
@decreases(i)
def f(i: int) -> int:
    prove(False)  # FAILS
    return f(i) + 1
