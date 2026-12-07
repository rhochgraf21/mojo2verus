# verus-test: recursion.rs::termination_checked_before_definition2
# verus-expect: fail 2
@spec
@decreases(g(0) + i)
def f(i: int) -> int:
    return g(i) + 1  # FAILS


@spec
@decreases(f(0) + i)
def g(i: int) -> int:
    return f(i) + 1  # FAILS
