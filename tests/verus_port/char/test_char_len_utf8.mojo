# verus-test: char.rs::test_char_len_utf8
# verus-expect: ok
# Rust `char::len_utf8()` is Mojo `Codepoint.utf8_byte_length()`.
def test():
    var a = Codepoint.ord("a").utf8_byte_length()  # ASCII, U+0061
    prove(a == 1)
    var b = Codepoint.ord("£").utf8_byte_length()  # £, U+00A3
    prove(b == 2)
    var c = Codepoint.ord("€").utf8_byte_length()  # €, U+20AC
    prove(c == 3)
    var d = Codepoint.ord("\U0001f600").utf8_byte_length()  # 😀, U+1F600
    prove(d == 4)
