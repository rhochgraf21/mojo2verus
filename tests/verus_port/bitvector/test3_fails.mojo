# verus-test: bitvector.rs::test3_fails
# verus-expect: fail 1
@proof
def test3(b: UInt32):
    prove(b & 0 > 0, by=bit_vector)  # FAILS
