# verus-test: assert_bitvector_by.rs::test2
# verus-expect: ok
# Verus `add/mul(a, b)` on u32/u64 wrap: `UInt64(a + b)`; `!x` is `~x`; proof-mode `let` is a `ghost(...)` value.
@ensures(result == UInt64(b1) * 0x100000000 + UInt64(b2))
def concat_bits(b1: UInt32, b2: UInt32) -> UInt64:
    var b: UInt64 = UInt64(b1) << 32 | UInt64(b2)
    prove(b == UInt64(UInt64(UInt64(b1) * 0x100000000) + UInt64(b2)), by=bit_vector,
          requires=(b == UInt64(b1) << 32 | UInt64(b2),))
    return b
