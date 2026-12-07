# verus-test: loops_no_spinoff.rs::recursive_call_in_loop3
# verus-expect: ok
@partial
@decreases(x)
def test1(x: UInt):
    if x == 0:
        return
    var i: UInt = 0
    while i < 10:
        test1(x - 1)
        var j: UInt = 0
        while j * 2 < 5:
            invariant(j <= 4)
            test1(x - 1)
            j = j + 1
        i = i + 1
