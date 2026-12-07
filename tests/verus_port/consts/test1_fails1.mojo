# verus-test: consts.rs::test1_fails1
# verus-expect: fail 1
# `spec const S: int = e` -> zero-argument @spec function.
@spec
def f() -> int:
    return 1


comptime C: UInt64 = 3 + 5


@spec
def S() -> int:
    return C + f()


def test1():
    var x = C
    prove(x == 8)
    prove(S() == 10)  # FAILS
