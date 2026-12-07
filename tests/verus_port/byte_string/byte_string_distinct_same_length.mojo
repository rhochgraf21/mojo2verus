# verus-test: byte_string.rs::byte_string_distinct_same_length
# verus-expect: ok
# `const X: &[u8; 3] = b"ABC"` is `comptime X = "ABC"` viewed through `as_bytes()`; `!(X === Y)` is `!=`.
comptime X = "ABC"
comptime Y = "XYZ"


def test():
    prove(X.as_bytes() != Y.as_bytes())
