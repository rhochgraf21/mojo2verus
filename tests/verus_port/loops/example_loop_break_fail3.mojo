# verus-test: loops.rs::example_loop_break_fail3
# verus-expect: fail 1
# Verus reports the failing loop `ensures` at the `break`; the port's loop_ensures is asserted after the loop.
def test():
    var i: Int8 = 0
    while True:
        invariant(i <= 9)
        invariant(0 <= i and i <= 10)
        loop_ensures(1 <= i)  # FAILS
        decreases(10 - i)
        break
    prove(1 <= i and i <= 10)
