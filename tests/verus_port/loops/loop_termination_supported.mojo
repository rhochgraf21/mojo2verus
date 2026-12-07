# verus-test: loops.rs::loop_termination_supported
# verus-expect: ok
def test():
    var a: UInt64 = 0
    while a < 100:
        invariant(a <= 100)
        decreases(100 - a)
        a = a + 1
