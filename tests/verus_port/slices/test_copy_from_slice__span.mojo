# verus-test: slices.rs::test_copy_from_slice
# verus-expect: ok
# Span variant: `dst: &mut [u8]` is a `Span[mut=True, UInt8, _]`, `src: &[u8]` a `Span[UInt8, _]`;
# `dst.copy_from_slice(src)` is `dst.copy_from(src)` (it aborts unless the lengths match, like Rust).
@requires(len(dst) == len(src))
@ensures(dst == src)
def test(dst: Span[mut=True, UInt8, _], src: Span[UInt8, _]):
    dst.copy_from(src)
