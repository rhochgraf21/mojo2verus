# verus-test: slices.rs::test_slice_reverse
# verus-expect: ok
# `&mut [u8]` is a `mut s: List[UInt8]`; `s.reverse()` is `s.reverse()`; `seq![..]` is a list literal.
@requires(s == [1, 2, 3])
def test(mut s: List[UInt8]):
    s.reverse()
    prove(s == [3, 2, 1])
