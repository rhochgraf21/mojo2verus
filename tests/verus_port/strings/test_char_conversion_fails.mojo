# verus-test: strings.rs::test_char_conversion_fails
# verus-expect: fail 1
# Rust `char` is Mojo `Codepoint`; `c as u8` (truncating) is `UInt8(c.to_u32())`.
def test_char_conversion_fails():
    var z = Codepoint.ord("ž")
    var d = UInt8(z.to_u32())
    prove(d == 382)  # FAILS
