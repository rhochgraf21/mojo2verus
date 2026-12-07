# verus-test: strings.rs::test_char_conversion_u32
# verus-expect: ok
# Rust `char` is Mojo `Codepoint`; `c as u32` is `c.to_u32()`.
def test():
    var z = Codepoint.ord("ž")
    var d = z.to_u32()
    prove(d == 382)
