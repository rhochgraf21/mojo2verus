# verus-test: recursion.rs::termination_checked_before_definition4
# verus-expect: ok
@spec
@decreases(i)
def f(i: int) -> int:
    if i > 0:
        return 2 + f(g(i - 1))
    else:
        return 0


@spec
def g(i: int) -> int:
    return i
