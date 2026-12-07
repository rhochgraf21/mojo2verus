# verus-test: bitvector.rs::test1_fails
# verus-expect: fail 1
@proof
def test1(b: UInt32):
    prove(b | b > b, by=bit_vector)  # FAILS
