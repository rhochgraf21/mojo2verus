# verus-test: loops.rs::loop2_fail2
# verus-expect: fail 1
# Verus (loop isolation): the outer invariant `i == 0` must hold at `break`; mojo2verus checks it only at
# the loop head, so the failure moves to the assertion after the loop.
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
            break  # FAILS
        i = i - 1
    prove(i == 0)
