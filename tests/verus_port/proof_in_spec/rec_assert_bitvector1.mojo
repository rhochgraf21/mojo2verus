# verus-test: proof_in_spec.rs::rec_assert_bitvector1
# verus-expect: ok
# `proof { ... }` inside a spec fn body -> the proof statements (`prove`/`assume`/`use_lemma`) written directly
# in the `@spec` body before the `return` (the obvious DSL extension).
@spec
@decreases(i)
def f(i: UInt64) -> int:
    if i == 0:
        return 0
    else:
        prove(i >> 1 < i, by=bit_vector, requires=(i != 0,))
        return f(i >> 1)
