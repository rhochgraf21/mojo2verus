# verus-test: bitvector.rs::test4_fails
# verus-expect: fail 1
@proof
def test4(b: UInt32):
    prove((b << 2) >> 2 == b, by=bit_vector)  # FAILS
