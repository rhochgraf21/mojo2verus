# verus-test: proof_in_spec.rs::rec_cycle4
# verus-expect: fail 2
# `proof { ... }` inside a spec fn body -> the proof statements (`prove`/`assume`/`use_lemma`) written directly
# in the `@spec` body before the `return` (the obvious DSL extension).
@proof
@ensures(False)
@decreases(1)
def p():
    prove(f(3) == f(3) + 1)  # FAILS


@spec
@decreases(i)
def f(i: int) -> int:
    use_lemma(p())  # FAILS
    return f(i) + 1
