# verus-test: loops.rs::recursive_call_in_loop1
# verus-expect: ok
@decreases(x)
def test1(x: UInt):
    if x == 0:
        return
    for i in range(1):
        invariant(x >= 1)
        test1(x - 1)
