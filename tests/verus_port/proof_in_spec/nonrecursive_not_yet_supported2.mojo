# verus-test: proof_in_spec.rs::nonrecursive_not_yet_supported2
# verus-expect: reject
# `proof { ... }` inside a spec fn body -> the proof statements (`prove`/`assume`/`use_lemma`) written directly
# in the `@spec` body before the `return` (the obvious DSL extension).
@spec
@decreases(i)
def f(i: int) -> int:
    prove(True)
    return 3
