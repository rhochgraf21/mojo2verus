# verus-test: assert_bitvector_by.rs::test1
# verus-expect: ok
# Verus `add/mul(a, b)` on u32/u64 wrap: `UInt64(a + b)`; `!x` is `~x`; proof-mode `let` is a `ghost(...)` value.
@proof
def test1(b1: UInt32):
    var b2 = ghost(~b1)
    prove(UInt32(b1 + b2) == 0xffffffff, by=bit_vector, requires=(b2 == ~b1,))
    prove(UInt32(b1 + b2) == 0xffffffff)
