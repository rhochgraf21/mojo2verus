# verus-test: arrays.rs::test_array_for_loop
# verus-expect: ok
# `it.index()` is `loop_index()`; `it.seq() == seq![0, 2, 4]` is stated about the iterated array.
def test():
    var ar: Array[UInt32, 3] = [UInt32(0), UInt32(2), UInt32(4)]

    var i: UInt = 0
    for x in ar:
        invariant(i == loop_index())
        invariant(ar[0] == 0 and ar[1] == 2 and ar[2] == 4)
        prove(x < 5)
        prove(x % 2 == 0)
        i = i + 1
