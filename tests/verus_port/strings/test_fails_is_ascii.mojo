# verus-test: strings.rs::test_fails_is_ascii
# verus-expect: fail 1
# vstd's `is_ascii()` has no Mojo method; it is the spec function `is_ascii` (every byte < 128).
# Mojo string literals are always transparent, so `reveal_strlit` has no counterpart (nothing to reveal).
@spec
def is_ascii(s: String) -> Bool:
    return forall(Int, lambda i: implies(0 <= i and i < s.byte_length(), s.as_bytes()[i] < 128))


def str_is_ascii_fails():
    var x = "à"
    prove(is_ascii(x))  # FAILS
