# verus-test: slices.rs::test_copy_from_slice_len_mismatch_fails
# verus-expect: fail 1
# Span variant: `dst.copy_from_slice(src)` is `dst.copy_from(src)` (aborts unless the lengths match).
def test(dst: Span[mut=True, UInt8, _], src: Span[UInt8, _]):
    dst.copy_from(src)  # FAILS: lengths may differ
