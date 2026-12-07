# verus-test: recursion.rs::termination_checked_before_definition3
# verus-expect: fail 3
@spec
@decreases(g(0) + h(0) + i)
def f(i: int) -> int:
    return g(i) + 1  # FAILS


@spec
@decreases(f(0) + h(0) + i)
def g(i: int) -> int:
    return f(i) + 1  # FAILS


@spec
@decreases(f(0) + i)
def h(i: int) -> int:
    return h(i) + 1  # FAILS
