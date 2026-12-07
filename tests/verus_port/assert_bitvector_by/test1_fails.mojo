# verus-test: assert_bitvector_by.rs::test1_fails
# verus-expect: fail 1
# Verus `add/mul(a, b)` on u32/u64 wrap: `UInt64(a + b)`; `!x` is `~x`; proof-mode `let` is a `ghost(...)` value.
@proof
def test1_fails(b: UInt32):
    prove((b << 2) == UInt32(b * 4), by=bit_vector)
    prove((b << 2) == UInt32(b * 4))

    prove((b << 1) == UInt32(b * 4), by=bit_vector)  # FAILS
