# verus-test: bitvector.rs::not_supported_int_in_by_bit_vector
# verus-expect: reject
@proof
def test_int(x: int, y: int):
    prove(x == y, by=bit_vector)
