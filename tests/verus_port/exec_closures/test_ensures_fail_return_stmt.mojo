# verus-test: exec_closures.rs::test_ensures_fail_return_stmt
# verus-expect: fail 1
# A Mojo function body always returns with `return`, so this is the same port as test_ensures_fail.
def testfn():
    @requires(y == 2)
    @ensures(result == 3)  # FAILS
    def f(y: UInt64) -> UInt64:
        return y
