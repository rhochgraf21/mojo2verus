# verus-test: exec_closures.rs::test_ensures_fail
# verus-expect: fail 1
def testfn():
    @requires(y == 2)
    @ensures(result == 3)  # FAILS
    def f(y: UInt64) -> UInt64:
        return y
