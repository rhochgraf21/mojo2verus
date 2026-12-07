# verus-test: loops_no_spinoff.rs::mut_ref_havoc_loop_2_regression_231
# verus-expect: fail 1
def update_x(mut x: Bool):
    x = False


@partial
def foo2():
    var x = True
    var i = 0
    while i < 5:
        i = i + 1
        update_x(x)
    prove(x == True)  # FAILS
