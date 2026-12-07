# verus-test: assert_bitvector_by.rs::test3
# verus-expect: ok
# Verus `add/mul(a, b)` on u32/u64 wrap: `UInt64(a + b)`; `!x` is `~x`; proof-mode `let` is a `ghost(...)` value.
@ensures(b == UInt64(result[0]) * 0x100000000 + UInt64(result[1]))
def split_bits(b: UInt64) -> Tuple[UInt32, UInt32]:
    var b1 = UInt32(b >> 32)
    var b2 = UInt32(b & 0x00000000ffffffff)
    prove(b == UInt64(UInt64(UInt64(b1) * 0x100000000) + UInt64(b2)), by=bit_vector,
          requires=(b1 == UInt32(b >> 32), b2 == UInt32(b & 0x00000000ffffffff)))
    return (b1, b2)
