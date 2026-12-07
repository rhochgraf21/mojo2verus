# verus-test: examples/std_test/vec_test.rs
# verus-expect: ok
# `extend_from_slice(b.as_slice())` is List.extend with a copy of b; `is_empty()` is `len(..) == 0`.
def vec_extend_slice_test():
    var a: List[UInt32] = [1, 2]
    var b: List[UInt32] = [3, 4]
    a.extend(b.copy())
    assert len(a) == 4
    assert a[0] == 1
    assert a[1] == 2
    assert a[2] == 3
    assert a[3] == 4
    assert len(b) == 2


def vec_is_empty_test():
    var empty: List[UInt64] = []
    var non_empty: List[UInt64] = [1]
    assert len(empty) == 0
    assert not (len(non_empty) == 0)
