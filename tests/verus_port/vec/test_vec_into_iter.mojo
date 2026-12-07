# verus-test: vec.rs::test_vec_into_iter
# verus-expect: ok
# `Vec` is `List`: `push` is `append`, `insert` is `insert`, `v1.append(&mut v2)` is `v1.extend(v2.copy());
# v2.clear()`, `remove(i)` is `pop(i)`, `swap_remove(i)` is `swap_elements(i, len - 1)` then `pop()`;
# `it.index()` is `loop_index()`, and `it.seq() == ...` is stated about the iterated list.
def test():
    var v1: List[UInt32] = []
    var v2: List[UInt32] = []
    v1.append(3)
    v1.append(4)
    prove(v1 == [UInt32(3), UInt32(4)])

    v2.append(5)
    prove(len(v2) == 1)
    v2.append(7)
    prove(len(v2) == 2)
    v2.insert(1, 6)
    prove(v2 == [UInt32(5), UInt32(6), UInt32(7)])

    v1.extend(v2.copy())
    v2.clear()
    prove(len(v2) == 0)
    prove(len(v1) == 5)
    prove(v1 == [UInt32(3), UInt32(4), UInt32(5), UInt32(6), UInt32(7)])
    _ = v1.pop(2)
    prove(v1 == [UInt32(3), UInt32(4), UInt32(6), UInt32(7)])

    v1.append(8)
    v1.append(9)
    prove(v1 == [UInt32(3), UInt32(4), UInt32(6), UInt32(7), UInt32(8), UInt32(9)])

    v1.swap_elements(5, len(v1) - 1)
    _ = v1.pop()
    prove(v1 == [UInt32(3), UInt32(4), UInt32(6), UInt32(7), UInt32(8)])

    var i: UInt = 0
    for x in v1:
        invariant(i == loop_index())
        invariant(v1 == [UInt32(3), UInt32(4), UInt32(6), UInt32(7), UInt32(8)])
        prove(x > 2)
        prove(x < 10)
        i = i + 1
