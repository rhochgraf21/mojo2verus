# verus-test: slices.rs::test_copy_from_slice
# verus-expect: ok
# `dst: &mut [u8]`, `src: &[u8]` are `List[UInt8]` arguments; `dst.copy_from_slice(src)` is Mojo's
# `Span.copy_from` on spans of the lists (it aborts unless the lengths match, like Rust).
@requires(len(dst) == len(src))
@ensures(dst == src)
def test(mut dst: List[UInt8], src: List[UInt8]):
    Span(dst).copy_from(Span(src))
