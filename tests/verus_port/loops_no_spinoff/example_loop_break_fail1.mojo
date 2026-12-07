# verus-test: loops_no_spinoff.rs::example_loop_break_fail1
# verus-expect: fail 1
@partial
def test():
    var i: Int8 = 10
    while True:
        invariant(0 <= i and i <= 9)  # FAILS
        prove(i <= 9)
        i = i + 1
        if i == 10:
            break
    prove(1 <= i and i <= 10)
