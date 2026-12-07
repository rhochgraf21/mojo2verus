# verus-test: proof_in_spec.rs::rec_assume
# verus-expect: ok
# `proof { ... }` inside a spec fn body -> the proof statements (`prove`/`assume`/`use_lemma`) written directly
# in the `@spec` body before the `return`.
@spec
@decreases(i)
def f(i: int) -> int:
    assume(False)
    return f(i) + 1
