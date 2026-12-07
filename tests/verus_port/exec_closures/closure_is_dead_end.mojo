# verus-test: exec_closures.rs::closure_is_dead_end
# verus-expect: fail 1
def test():
    def f(x: UInt64):
        assume(False)

    prove(False)  # FAILS
