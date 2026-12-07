# verus-test: exec_closures.rs::test_assert_requires_fail
# verus-expect: fail 1
def testfn():
    @requires(y == 2)
    def f(y: UInt64):
        pass

    prove(f.requires(3))  # FAILS
