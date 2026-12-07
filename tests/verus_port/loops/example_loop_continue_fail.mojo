# verus-test: loops.rs::example_loop_continue_fail
# verus-expect: fail 1
def test():
    var i: Int8 = 0
    while True:
        invariant(i <= 9)
        invariant(0 <= i and i <= 10)
        loop_ensures(1 <= i)
        decreases(10 - i)
        prove(i <= 9)
        i = i + 1
        if i == 10:
            continue  # FAILS
        if i == 10:
            break
    prove(1 <= i and i <= 10)
