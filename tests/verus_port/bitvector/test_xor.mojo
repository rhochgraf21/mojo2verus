# verus-test: bitvector.rs::test_xor
# verus-expect: fail 3
def test_xor(x: UInt16, y: UInt16, z: Int16):
    prove((x ^ y) == UInt16(Int16(x) ^ Int16(y)), by=bit_vector)
    prove((x ^ y) == (Int16(x) ^ Int16(y)), by=bit_vector)  # FAILS
    prove((x ^ 0x7777) & 0x8000 == x & 0x8000, by=bit_vector)
    prove((z ^ 0x7777) & Int16(UInt16(0x8000)) == z & Int16(UInt16(0x8000)), by=bit_vector)

    prove((Int32(x) ^ Int32(z)) == (x ^ UInt16(z)), by=bit_vector)  # FAILS
    prove((Int32(x) ^ Int32(z)) == (Int16(x) ^ z), by=bit_vector)  # FAILS
    prove((Int32(x) ^ Int32(z)) == Int32(UInt32(x ^ UInt16(z)) | (UInt32(0xffff0000) if z < 0 else UInt32(0))), by=bit_vector)
