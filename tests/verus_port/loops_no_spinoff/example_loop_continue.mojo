# verus-test: loops_no_spinoff.rs::example_loop_continue
# verus-expect: ok
@partial
def test():
    var i: Int8 = 0
    while True:
        invariant(0 <= i and i <= 9)
        prove(i <= 9)
        i = i + 1
        if i == 5:
            continue
        if i == 10:
            break
    prove(1 <= i and i <= 10)
