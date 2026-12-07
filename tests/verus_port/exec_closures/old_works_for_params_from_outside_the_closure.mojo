# verus-test: exec_closures.rs::old_works_for_params_from_outside_the_closure
# verus-expect: ok
@requires(b == True)
def foo(mut b: Bool):
    b = False

    def f(i: UInt64) {b}:
        prove(b == False)
        prove(old(b) == True)
