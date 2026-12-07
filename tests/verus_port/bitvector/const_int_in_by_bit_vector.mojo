# verus-test: bitvector.rs::const_int_in_by_bit_vector
# verus-expect: ok
# Unsuffixed literals in Mojo specs are `int`, like Verus's `0int`.
@proof
def test_int():
    prove(0 == 0, by=bit_vector)
