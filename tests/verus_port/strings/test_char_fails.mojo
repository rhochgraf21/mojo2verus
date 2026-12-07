# verus-test: strings.rs::test_char_fails
# verus-expect: fail 1
# Rust `char` is Mojo `Codepoint`.
def test_char_fails():
    var c = Codepoint.ord("c")
    prove(c == Codepoint.ord("a"))  # FAILS
