# verus-test: loops.rs::test_nested_for_loops
# verus-expect: ok
def test():
    var count: UInt64 = 0
    for i in range(UInt64(0), UInt64(3)):
        invariant(count == i * 4)
        for j in range(UInt64(0), UInt64(4)):
            invariant(count == i * 4 + j)
            invariant(i < 3)
            count += 1
    prove(count == 12)
