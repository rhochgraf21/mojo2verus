# verus-test: exec_closures.rs::test_call_requires_fail
# verus-expect: fail 1
def testfn():
    @requires(y == 2)
    def f(y: UInt64):
        pass

    f(3)  # FAILS
