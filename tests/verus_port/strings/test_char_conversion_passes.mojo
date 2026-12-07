# verus-test: strings.rs::test_char_conversion_passes
# verus-expect: ok
# Rust `char` is Mojo `Codepoint`; `c as u8` (truncating) is `UInt8(c.to_u32())`.
def test_char_conversion_passes():
    var c = Codepoint.ord("c")
    var d = UInt8(c.to_u32())
    prove(d == 99)
