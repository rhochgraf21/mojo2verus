# verus-test: triggers.rs::test_arith_function_trigger
# verus-expect: ok
# `uninterp spec fn` is `@spec @trusted` with a `...` body.
@spec
@trusted
def f(i: int) -> Bool:
    ...


@proof
def test(x: int):
    assume(forall(Int, lambda i: implies(trigger(f(i)), trigger(i + 1) >= 7)))
    assume(f(x))
    prove(x + 1 >= 7)
    prove(x + 2 >= 8)
