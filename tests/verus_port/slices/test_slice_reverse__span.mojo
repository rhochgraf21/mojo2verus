# verus-test: slices.rs::test_slice_reverse
# verus-expect: ok
# Span variant: `&mut [u8]` is a `Span[mut=True, UInt8, _]`; `s.reverse()` is Mojo's `Span.reverse()`;
# `seq![..]` is a list literal.
@requires(s == [1, 2, 3])
def test(s: Span[mut=True, UInt8, _]):
    s.reverse()
    prove(s == [3, 2, 1])
