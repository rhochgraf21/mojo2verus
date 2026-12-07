# verus-test: strings.rs::test_strslice_get
# verus-expect: ok
# vstd's `is_ascii()` has no Mojo method; it is the spec function `is_ascii` (every byte < 128).
# Mojo string literals are always transparent, so `reveal_strlit` has no counterpart (nothing to reveal).
# `get_char(0) as u8` on an ASCII string is its first byte `x.as_bytes()[0]`.
@spec
def is_ascii(s: String) -> Bool:
    return forall(Int, lambda i: implies(0 <= i and i < s.byte_length(), s.as_bytes()[i] < 128))


@requires(is_ascii(x))
@requires(x.count_codepoints() > 10)
def test_strslice_get_passes(x: String) -> UInt8:
    var x0 = x.as_bytes()[0]
    return x0
