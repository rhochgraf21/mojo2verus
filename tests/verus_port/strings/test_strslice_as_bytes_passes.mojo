# verus-test: strings.rs::test_strslice_as_bytes_passes
# verus-expect: ok
# vstd's `is_ascii()` has no Mojo method; it is the spec function `is_ascii` (every byte < 128).
# Mojo string literals are always transparent, so `reveal_strlit` has no counterpart (nothing to reveal).
# `as_bytes_vec()` is `List[UInt8](x.as_bytes())`.
@spec
def is_ascii(s: String) -> Bool:
    return forall(Int, lambda i: implies(0 <= i and i < s.byte_length(), s.as_bytes()[i] < 128))


@requires(is_ascii(x))
@requires(x.count_codepoints() > 10)
@ensures(len(result) > 10)
def test_strslice_as_bytes(x: String) -> List[UInt8]:
    return List[UInt8](x.as_bytes())
