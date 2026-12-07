# verus-test: proof_in_spec.rs::rec_cycle5
# verus-expect: reject
# `proof { ... }` inside a spec fn body -> the proof statements (`prove`/`assume`/`use_lemma`) written directly
# in the `@spec` body before the `return` (the obvious DSL extension).
@proof
@ensures(False)
def p():
    prove(f(3) == f(3) + 1)


@spec
@decreases(i)
def f(i: int) -> int:
    use_lemma(p())
    return f(i) + 1
