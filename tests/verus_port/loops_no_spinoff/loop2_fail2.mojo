# verus-test: loops_no_spinoff.rs::loop2_fail2
# verus-expect: fail 1
@partial
def test(b: Bool):
    var i: Int8 = 0
    while True:
        invariant(i == 0)
        i = i + 1
        while True:
            invariant(i == 1)
            break
        if b:
            break
        i = i - 1
    prove(i == 0)  # FAILS
