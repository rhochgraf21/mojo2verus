# verus-test: strings.rs::test_string_deref
# verus-expect: ok
# vstd's `is_ascii()` has no Mojo method; it is the spec function `is_ascii` (every byte < 128).
# Mojo string literals are always transparent, so `reveal_strlit` has no counterpart (nothing to reveal).
# `&s` (deref to `&str`) is `StringSlice(s)`.
@spec
def is_ascii(s: String) -> Bool:
    return forall(Int, lambda i: implies(0 <= i and i < s.byte_length(), s.as_bytes()[i] < 128))


def test_string_deref():
    var s: String = String("hello")
    var slice = StringSlice(s)
    prove(String(slice) == s)
    prove(is_ascii(String(slice)) == is_ascii(s))
