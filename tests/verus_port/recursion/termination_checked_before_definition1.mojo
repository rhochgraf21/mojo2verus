# verus-test: recursion.rs::termination_checked_before_definition1
# verus-expect: fail 1
@spec
@decreases(f(0) + i)
def f(i: int) -> int:
    return f(i) + 1  # FAILS
