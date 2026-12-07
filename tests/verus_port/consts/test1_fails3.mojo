# verus-test: consts.rs::test1_fails3
# verus-expect: reject
# `spec const` -> zero-argument @spec function.
@spec
def C() -> UInt64:
    return S()


@spec
def S() -> UInt64:
    return C()
