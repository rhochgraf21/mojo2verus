# verus-test: bitvector.rs::test2_fails
# verus-expect: fail 1
# Verus `add/sub/mul(a, b)` on u32 are wrapping: `UInt32(a + b)` etc.; `!x` is Mojo `~x`; unsigned `/` is `//`.
@proof
def test2(b: UInt32):
    prove(UInt32(b + 1) == b, by=bit_vector)  # FAILS
