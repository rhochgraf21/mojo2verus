# verus-test: summer_school.rs::e04_fail
# verus-expect: fail 1
@spec
def at_least_twice_as_big_a(a: int, b: int) -> Bool:
    return a >= 2 * b


@spec
def at_least_twice_as_big_b(a: int, b: int) -> Bool:
    return a >= 2 * b


@spec
def double(a: int) -> int:
    return 2 * a


@proof
def four_times_is_pretty_big(x: int):
    prove(at_least_twice_as_big_a(double(double(x)), x))  # FAILS
