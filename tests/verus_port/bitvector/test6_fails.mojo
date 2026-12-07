# verus-test: bitvector.rs::test6_fails
# verus-expect: fail 1
# Verus `add/sub/mul(a, b)` on u32 are wrapping: `UInt32(a + b)` etc.; `!x` is Mojo `~x`; unsigned `/` is `//`.
@proof
def test6(b: UInt32):
    prove(b << 2 == UInt32(b * 4), by=bit_vector)
    prove(b << 2 == b * 4)  # FAILS
