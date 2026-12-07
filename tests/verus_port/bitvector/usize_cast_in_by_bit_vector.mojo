# verus-test: bitvector.rs::usize_cast_in_by_bit_vector
# verus-expect: ok
@proof
def test_usize(x: UInt64):
    prove(UInt(x) == UInt(x), by=bit_vector)
