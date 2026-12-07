# verus-test: loops_no_spinoff.rs::loop2_ok
# verus-expect: ok
@partial
def test(b: Bool):
    var i: Int8 = 0
    while True:
        invariant(i == 0)
        i = i + 1
        while True:
            invariant(i == 1)
            break
        i = i - 1
        if b:
            break
    prove(i == 0)
