# verus-test: bitvector.rs::test1
# verus-expect: ok
# Verus `add/sub/mul(a, b)` on u32 are wrapping: `UInt32(a + b)` etc.; `!x` is Mojo `~x`; unsigned `/` is `//`.
@proof
def test1(b: UInt32):
    prove(b & 7 == b % 8, by=bit_vector)
    prove(b & 7 == b % 8)

    prove(b ^ b == 0, by=bit_vector)
    prove(b ^ b == 0)

    prove(b & b == b, by=bit_vector)
    prove(b & b == b)

    prove(UInt32(UInt32(b + ~b) + 1) == 0, by=bit_vector)
    prove(UInt32(UInt32(b + ~b) + 1) == 0)

    prove(b | b == b, by=bit_vector)
    prove(b | b == b)

    prove(b & 0xff < 0x100, by=bit_vector)
    prove(b & 0xff < 0x100)
