# verus-test: loops_no_spinoff.rs::loop_termination_unsupported
# verus-expect: ok
@partial
def test():
    var a: UInt64 = 0
    while a < 100:
        invariant(a <= 100)
        decreases(100 - a)
        a = a + 1
