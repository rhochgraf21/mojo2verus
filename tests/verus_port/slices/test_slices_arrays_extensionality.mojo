# verus-test: slices.rs::test_slices_arrays_extensionality
# verus-expect: ok
# Slices are `List[UInt64]`, arrays `Array[UInt64, 3]`; spec `==` compares Seq views.
def test_slice():
    var sl1: List[UInt64] = [0, 2, 4]
    var sl2: List[UInt64] = [0, 2, 4]

    prove(sl1 == sl2)


def test_array():
    var ar1: Array[UInt64, 3] = [0, 2, 4]
    var ar2: Array[UInt64, 3] = [0, 2, 4]

    prove(ar1 == ar2)


@requires(a == b)
def test_array_views(a: Array[UInt64, 3], b: Array[UInt64, 3]):
    prove(a == b)


@requires(a == b)
def test_slice_views(a: List[UInt64], b: List[UInt64]):
    prove(a == b)
