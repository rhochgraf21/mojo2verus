# verus-test: strings.rs::test_string_1_pass
# verus-expect: ok
# vstd's `is_ascii()` has no Mojo method; it is the spec function `is_ascii` (every byte < 128).
# Mojo string literals are always transparent, so `reveal_strlit` has no counterpart (nothing to reveal).
# `String::from_str(s)` is `String(s)`.
@spec
def is_ascii(s: String) -> Bool:
    return forall(Int, lambda i: implies(0 <= i and i < s.byte_length(), s.as_bytes()[i] < 128))


def test():
    var a = String("A")
    prove(a == "A")
    prove(is_ascii(a))
