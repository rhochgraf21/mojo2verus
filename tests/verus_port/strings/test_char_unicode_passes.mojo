# verus-test: strings.rs::test_char_unicode_passes
# verus-expect: ok
# Rust `char` is Mojo `Codepoint`.
def test_char_unicode_passes():
    var a = Codepoint.ord("💩")
    prove(a == Codepoint.ord("💩"))
