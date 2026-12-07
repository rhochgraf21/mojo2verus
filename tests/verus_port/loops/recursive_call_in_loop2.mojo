# verus-test: loops.rs::recursive_call_in_loop2
# verus-expect: ok
@decreases(x)
def test1(x: UInt):
    if x == 0:
        return
    var i: UInt = 0
    while i < 10:
        invariant(x >= 1)
        decreases(10 - i)
        test1(x - 1)
        var j: UInt = 0
        while j * 2 < 5:
            invariant(x >= 1)
            invariant(j <= 4)
            decreases(4 - j)
            test1(x - 1)
            j = j + 1
        i = i + 1
