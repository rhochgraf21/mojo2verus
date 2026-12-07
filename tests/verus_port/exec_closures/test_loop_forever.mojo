# verus-test: exec_closures.rs::test_loop_forever
# verus-expect: ok
# `exec_allows_no_decreases_clause` is `@partial`; `loop { }` is `while True: pass`.
def testfn():
    @partial
    @requires(y == 2)
    @ensures(False)
    def f(y: UInt64):
        while True:
            pass

    f(2)
    prove(False)
