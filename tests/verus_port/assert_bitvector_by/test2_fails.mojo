# verus-test: assert_bitvector_by.rs::test2_fails
# verus-expect: fail 1
@proof
def test2_fails(b1: UInt32):
    prove((b1 << 1) == 0x200, by=bit_vector, requires=(b1 == 0x100,))  # FAILS
    prove((b1 << 1) == 0x200)
