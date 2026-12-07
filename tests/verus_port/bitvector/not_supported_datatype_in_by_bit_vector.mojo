# verus-test: bitvector.rs::not_supported_datatype_in_by_bit_vector
# verus-expect: reject
@fieldwise_init
struct X(Copyable):
    pass


@proof
def test_int(x: X, y: X):
    prove(x == y, by=bit_vector)
