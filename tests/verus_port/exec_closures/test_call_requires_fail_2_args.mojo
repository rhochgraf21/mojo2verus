# verus-test: exec_closures.rs::test_call_requires_fail_2_args
# verus-expect: fail 1
def testfn():
    @requires(x == y)
    def f(x: UInt64, y: UInt64):
        pass

    f(3, 4)  # FAILS
