# verus-test: byte_string.rs::byte_string_same_literal_equal
# verus-expect: ok
# `const X: &[u8; 3] = b"ABC"` is `comptime X = "ABC"` viewed through `as_bytes()`; `===` is `==`.
comptime X = "ABC"
comptime Y = "ABC"


def test():
    prove(X.as_bytes() == Y.as_bytes())
