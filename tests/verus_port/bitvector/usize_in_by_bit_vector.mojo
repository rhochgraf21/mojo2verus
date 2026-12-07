# verus-test: bitvector.rs::usize_in_by_bit_vector
# verus-expect: ok
# usize is Mojo `UInt`.
@proof
def test_usize(x: UInt):
    prove(x & x == x, by=bit_vector)
