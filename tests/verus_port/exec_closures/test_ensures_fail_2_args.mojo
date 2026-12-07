# verus-test: exec_closures.rs::test_ensures_fail_2_args
# verus-expect: fail 1
def testfn():
    @requires(x == y)
    @ensures(result == x)  # FAILS
    def f(x: UInt64, y: UInt64) -> UInt64:
        return UInt64(0)
