# verus-test: slices.rs::test_slice_contains
# verus-expect: ok
# `&[u8]` literal is a `List[UInt8]`; `values.contains(&x)` is `x in values`.
def test():
    var values: List[UInt8] = [1, 2, 3]

    prove(UInt8(2) in values)
    prove(not (UInt8(4) in values))
