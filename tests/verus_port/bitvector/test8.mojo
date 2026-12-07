# verus-test: bitvector.rs::test8
# verus-expect: ok
@proof
def test8(b: UInt32):
    prove(forall(UInt32, lambda a, b: trigger(a & b) == b & a), by=bit_vector)
    prove(b & 0xff < 0x100, by=bit_vector)
    prove(0xff & b < 0x100)
