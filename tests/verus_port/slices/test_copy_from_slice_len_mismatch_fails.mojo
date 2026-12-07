# verus-test: slices.rs::test_copy_from_slice_len_mismatch_fails
# verus-expect: fail 1
# `dst.copy_from_slice(src)` is `Span(dst).copy_from(Span(src))` (aborts unless the lengths match).
def test(mut dst: List[UInt8], src: List[UInt8]):
    Span(dst).copy_from(Span(src))  # FAILS: lengths may differ
