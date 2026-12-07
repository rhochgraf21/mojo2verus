# verus-test: bitvector.rs::test7
# verus-expect: ok
# Verus `add/sub/mul(a, b)` on u32 are wrapping: `UInt32(a + b)` etc.; `!x` is Mojo `~x`; unsigned `/` is `//`.
@proof
def test7(b1: UInt64, b2: UInt64, b3: UInt64):
    prove(implies(~b1 != ~b2, not (b1 == b2)), by=bit_vector)
    prove(implies(b1 == 1 and b2 == b3, UInt64(b1 + b2) == UInt64(b3 + 1)), by=bit_vector)
    prove(implies(b1 == b2, ~b1 == ~b2), by=bit_vector)
    prove(b1 == ~(~b1), by=bit_vector)
