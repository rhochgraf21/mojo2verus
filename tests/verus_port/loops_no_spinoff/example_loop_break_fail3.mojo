# verus-test: loops_no_spinoff.rs::example_loop_break_fail3
# verus-expect: fail 1
@partial
def test():
    var i: Int8 = 0
    while True:
        invariant(0 <= i and i <= 9)
        break
    prove(1 <= i and i <= 10)  # FAILS
