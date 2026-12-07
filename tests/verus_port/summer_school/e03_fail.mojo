# verus-test: summer_school.rs::e03_fail
# verus-expect: fail 2
@spec
def double(val: int) -> int:
    return 2 * val


@proof
def double_is_like_plus(p: int):
    prove(double(-2) == 4)  # FAILS


@proof
def foo4(val: int):
    prove(double(val) == val + val + val)  # FAILS
