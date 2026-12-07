# verus-test: exec_closures.rs::test_requires_is_about_external_var
# verus-expect: ok
def testfn(b: Bool):
    @partial
    @requires(y == 2)
    @ensures(b)
    def f(y: UInt64) {b}:
        if not b:
            while True:
                pass

    f(2)
    prove(b)
