# verus-test: exec_closures.rs::test_call_ensures_fail_2_args
# verus-expect: fail 1
def testfn():
    @requires(x == y)
    @ensures(result == x)
    def f(x: UInt64, y: UInt64) -> UInt64:
        return y

    var z = f(10, 10)
    prove(z == 11)  # FAILS
