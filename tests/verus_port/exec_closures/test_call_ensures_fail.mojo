# verus-test: exec_closures.rs::test_call_ensures_fail
# verus-expect: fail 1
def testfn():
    @requires(y == 2)
    @ensures(result == 2)
    def f(y: UInt64) -> UInt64:
        return y

    var z = f(2)
    prove(z == 3)  # FAILS
