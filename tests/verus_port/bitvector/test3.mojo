# verus-test: bitvector.rs::test3
# verus-expect: ok
# Verus `add/sub/mul(a, b)` on u32 are wrapping: `UInt32(a + b)` etc.; `!x` is Mojo `~x`; unsigned `/` is `//`.
@proof
def test3(b: UInt32):
    prove(UInt32(UInt32(2 * b) - b) == b, by=bit_vector)
    prove(UInt32(UInt32(2 * b) - b) == b)

    prove(b <= b, by=bit_vector)
    prove(b >= b, by=bit_vector)

    prove(b & b & b == b | b | (b ^ b), by=bit_vector)
    prove(b & b & b == b | b | (b ^ b))
