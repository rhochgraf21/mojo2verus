# verus-test: summer_school.rs::e03_pass
# verus-expect: ok
@spec
def double(val: int) -> int:
    return 2 * val


@proof
def double_is_like_plus(p: int):
    prove(double(6) == 6 + 6)
    prove(double(-2) == -4)


@proof
def foo4(val: int):
    prove(double(val) == val + val)
