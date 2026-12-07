# verus-test: triggers.rs::test_arith_auto2
# verus-expect: ok
# `uninterp spec fn` is `@spec @trusted` with a `...` body.
# Verus int `i / 2` (Euclidean, positive divisor) is floor division `i // 2`.
@spec
@trusted
def f(i: int) -> Bool:
    ...


@proof
def test(x: int):
    assume(forall(Int, lambda i: trigger(f(i // 2)) == f(i // 2)))
