# verus-test: bitvector.rs::test6_fails2
# verus-expect: fail 1
@proof
def test6(b: UInt32):
    prove(b << 2 == b * 4, by=bit_vector)  # FAILS
