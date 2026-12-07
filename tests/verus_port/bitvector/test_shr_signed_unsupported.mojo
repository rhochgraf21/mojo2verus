# verus-test: bitvector.rs::test_shr_signed_unsupported
# verus-expect: reject
def test_shl_neg(x: Int32, y: Int32):
    prove(x >> y == x, by=bit_vector)
