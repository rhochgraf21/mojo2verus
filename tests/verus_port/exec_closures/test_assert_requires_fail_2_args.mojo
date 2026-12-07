# verus-test: exec_closures.rs::test_assert_requires_fail_2_args
# verus-expect: fail 1
def testfn():
    @requires(y == x)
    def f(x: UInt64, y: UInt64):
        pass

    prove(f.requires(3, 4))  # FAILS
