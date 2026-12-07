# verus-test: slices.rs::test_slice_contains
# verus-expect: ok
# Span variant: the `&[u8]` literal is a `Span` over a local list; `values.contains(&x)` is `x in values`.
def test():
    var arr: List[UInt8] = [1, 2, 3]
    var values = Span(arr)

    prove(UInt8(2) in values)
    prove(not (UInt8(4) in values))
