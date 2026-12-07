# verus-test: bitvector.rs::test8_ok
# verus-expect: ok
@proof
def test8(b: Int32):
    prove(b <= b, by=bit_vector)
