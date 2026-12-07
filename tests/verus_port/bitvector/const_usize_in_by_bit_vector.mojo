# verus-test: bitvector.rs::const_usize_in_by_bit_vector
# verus-expect: ok
@proof
def test_usize():
    prove(UInt(1) == UInt(1), by=bit_vector)
