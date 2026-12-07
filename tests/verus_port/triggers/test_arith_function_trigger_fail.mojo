# verus-test: triggers.rs::test_arith_function_trigger_fail
# verus-expect: fail 1
# `uninterp spec fn` is `@spec @trusted` with a `...` body.
@spec
@trusted
def f(i: int) -> Bool:
    ...


@proof
def test(x: int):
    assume(forall(Int, lambda i: implies(trigger(f(i)), trigger(i + 1) >= 7)))
    assume(f(x))
    prove(x + 2 >= 8)  # FAILS
