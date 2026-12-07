# verus-test: slices.rs::test_slices_arrays_extensionality
# verus-expect: ok
# Span variant: slices are `Span[UInt64, _]` (over local lists), arrays `Array[UInt64, 3]`; spec `==`
# compares the Seq views.
def test_slice():
    var l1: List[UInt64] = [0, 2, 4]
    var l2: List[UInt64] = [0, 2, 4]
    var sl1 = Span(l1)
    var sl2 = Span(l2)

    prove(sl1 == sl2)


def test_array():
    var ar1: Array[UInt64, 3] = [0, 2, 4]
    var ar2: Array[UInt64, 3] = [0, 2, 4]

    prove(ar1 == ar2)


@requires(a == b)
def test_array_views(a: Array[UInt64, 3], b: Array[UInt64, 3]):
    prove(a == b)


@requires(a == b)
def test_slice_views(a: Span[UInt64, _], b: Span[UInt64, _]):
    prove(a == b)
