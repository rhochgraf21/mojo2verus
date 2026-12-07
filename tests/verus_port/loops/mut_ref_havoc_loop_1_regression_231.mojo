# verus-test: loops.rs::mut_ref_havoc_loop_1_regression_231
# verus-expect: fail 1
def update_x(mut x: Bool):
    x = False


@requires(x == True)
def foo(mut x: Bool):
    prove(x == True)
    var i = 0
    while i < 5:
        decreases(5 - i)
        i = i + 1
        update_x(x)
    prove(x == True)  # FAILS
