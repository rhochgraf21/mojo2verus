# verus-test: bitvector.rs::test5
# verus-expect: ok
@proof
def test5(u: UInt64):
    prove(UInt32(u >> 32) == UInt32(u // 0x100000000), by=bit_vector)
    prove(UInt32(u >> 32) == UInt32(u // 0x100000000))
