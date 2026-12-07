# verus-test: bitvector.rs::test7_fails
# verus-expect: fail 1
@proof
def test7(b: UInt32):
    prove(~UInt32(0) == UInt32(0xffffffff), by=bit_vector)
    prove(~UInt64(0) == UInt64(0xffffffffffffffff), by=bit_vector)
    prove(False)  # FAILS
