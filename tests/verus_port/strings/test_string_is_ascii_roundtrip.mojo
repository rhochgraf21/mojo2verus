# verus-test: strings.rs::test_string_is_ascii_roundtrip
# verus-expect: ok
# vstd's `is_ascii()` has no Mojo method; it is the spec function `is_ascii` (every byte < 128).
# Mojo string literals are always transparent, so `reveal_strlit` has no counterpart (nothing to reveal).
# `to_owned()` is `String(a)`; `as_str()` is an (implicit) copy.
@spec
def is_ascii(s: String) -> Bool:
    return forall(Int, lambda i: implies(0 <= i and i < s.byte_length(), s.as_bytes()[i] < 128))


def test():
    var a = "ABC"
    var b = String(a)
    var c = b
    prove(a == c)
    prove(is_ascii(a))
    prove(is_ascii(b))
    prove(is_ascii(c))
