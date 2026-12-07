# verus-test: consts.rs::test1_fails9
# verus-expect: reject
# `spec const` -> zero-argument @spec function, read from exec code.
@spec
def S() -> UInt64:
    return 1


def test1():
    var x = S()
