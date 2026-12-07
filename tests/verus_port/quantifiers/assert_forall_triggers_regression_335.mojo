# verus-test: quantifiers.rs::assert_forall_triggers_regression_335
# verus-expect: ok
# `assert forall |k| #![trigger f(k, z)] P by { }` (empty body) is `prove(forall(..., trigger(f(k, z)) ...))`.
@spec
def f(x: int, y: int) -> Bool:
    return True


@spec
def g(x: int, y: int) -> Bool:
    return True


@spec
def h(x: int, y: int) -> Bool:
    return True


@spec
def i(x: int, y: int) -> int:
    return 5


@proof
def test(z: int):
    prove(forall(Int, lambda k: implies(trigger(f(k, z)) and g(z, k), f(z, i(z, k)))))
