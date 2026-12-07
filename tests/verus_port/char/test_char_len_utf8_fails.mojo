# verus-test: char.rs::test_char_len_utf8_fails
# verus-expect: fail 1
# Rust `char::len_utf8()` is Mojo `Codepoint.utf8_byte_length()`.
def test():
    var a = Codepoint.ord("a").utf8_byte_length()
    prove(a == 2)  # FAILS
