# verus-test: loops.rs::basic_loop_fail
# verus-expect: fail 1
@partial
def test():
    var a: UInt32 = 5
    while True:
        invariant(a > 0)  # FAILS
        a = a - 1
