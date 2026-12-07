# verus-test: proof_in_spec.rs::rec_assert_result
# verus-expect: ok
# `proof { ... }` inside a spec fn body -> the proof statements (`prove`/`assume`/`use_lemma`) written directly
# in the `@spec` body before the `return` (the obvious DSL extension).
@spec
@decreases(i)
def f(i: int) -> int:
    if i <= 0:
        return 0
    else:
        var x = f(i - 1)
        prove(x < x + 1)
        return x + 1
