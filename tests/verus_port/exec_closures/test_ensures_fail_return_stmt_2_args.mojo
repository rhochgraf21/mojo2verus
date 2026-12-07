# verus-test: exec_closures.rs::test_ensures_fail_return_stmt_2_args
# verus-expect: fail 1
def testfn():
    @requires(y == 2)
    @ensures(result == 3)  # FAILS
    def f(x: UInt64, y: UInt64) -> UInt64:
        return UInt64(0)
