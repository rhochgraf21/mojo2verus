# verus-test: bitvector.rs::test2
# verus-expect: ok
# Verus `add/sub/mul(a, b)` on u32 are wrapping: `UInt32(a + b)` etc.; `!x` is Mojo `~x`; unsigned `/` is `//`.
@proof
def test2(b: UInt32):
    prove(b << 2 == UInt32(b * 4), by=bit_vector)
    prove(b << 2 == UInt32(b * 4))
    prove(implies(b < 256, b << 2 == b * 4))

    prove(b >> 1 == b // 2, by=bit_vector)
    prove(b >> 1 == b // 2)
