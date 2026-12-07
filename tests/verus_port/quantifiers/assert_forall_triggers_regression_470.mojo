# verus-test: quantifiers.rs::assert_forall_triggers_regression_470
# verus-expect: ok
# `#![auto]`: no trigger annotation (triggers chosen automatically).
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
    prove(forall(Int, lambda k: implies(f(k, z) and g(z, k), f(z, i(z, k)))))
