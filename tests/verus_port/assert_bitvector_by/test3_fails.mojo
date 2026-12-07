# verus-test: assert_bitvector_by.rs::test3_fails
# verus-expect: fail 1
@proof
@requires(b1 != b2)
def test3_fails(b1: UInt32, b2: UInt32):
    prove((b1 << 10) == (b2 << 10), by=bit_vector, requires=(b1 == b2,))  # FAILS
