# verus-test: strings.rs::test_char_passes
# verus-expect: ok
# Rust `char` is Mojo `Codepoint`; `'c'` is `Codepoint.ord("c")`.
def test_char_passes():
    var c = Codepoint.ord("c")
    prove(c == Codepoint.ord("c"))


def test_char_passes1():
    var c = Codepoint.ord("c")
    prove(c != Codepoint.ord("b"))
