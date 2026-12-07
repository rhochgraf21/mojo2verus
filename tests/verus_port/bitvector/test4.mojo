# verus-test: bitvector.rs::test4
# verus-expect: ok
# Verus `add/sub/mul(a, b)` on u32 are wrapping: `UInt32(a + b)` etc.; `!x` is Mojo `~x`; unsigned `/` is `//`.
@proof
def test4(u1: UInt32, u2: UInt32):
    prove(UInt64(u1) << 32 | UInt64(u2) == UInt64(UInt64(UInt64(u1) * 0x100000000) + UInt64(u2)), by=bit_vector)
    prove(UInt64(u1) << 32 | UInt64(u2) == UInt64(UInt64(UInt64(u1) * 0x100000000) + UInt64(u2)))
