# verus-test: loops_no_spinoff.rs::recursive_call_in_loop_mut_ref
# verus-expect: ok
@ensures(x <= old(x))
@decreases(x)
def test1(mut x: UInt):
    if x == 0:
        return
    var i: UInt = 0
    x -= 1
    while i < 10:
        invariant(x < old(x))
        decreases(10 - i)
        test1(x)
        i += 1
