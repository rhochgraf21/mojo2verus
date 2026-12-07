# verus-test: bitvector.rs::test5_fails
# verus-expect: fail 1
# Verus `add/sub/mul(a, b)` on u32 are wrapping: `UInt32(a + b)` etc.; `!x` is Mojo `~x`; unsigned `/` is `//`.
@proof
def test5(b: UInt32):
    prove((b << 1) == UInt32(b * 2), by=bit_vector)
    prove((b << 1) == UInt32(b * 4))  # FAILS
