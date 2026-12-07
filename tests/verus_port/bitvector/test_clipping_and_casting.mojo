# verus-test: bitvector.rs::test_clipping_and_casting
# verus-expect: fail 6
def test_clipping(a: UInt32, b: Int32):
    prove(UInt64(a) == a, by=bit_vector)
    prove(UInt16(a) == a, by=bit_vector)  # FAILS
    prove(UInt16(a) == UInt16(Int32(a)), by=bit_vector)

    prove(Int64(b) == b, by=bit_vector)
    prove(UInt64(b) == b, by=bit_vector)  # FAILS
    prove(Int16(b) == b, by=bit_vector)  # FAILS
    prove(Int16(b) == Int16(UInt64(b)), by=bit_vector)


def test_casting(x: UInt16, y: Int16):
    prove(UInt32(x) == x, by=bit_vector)
    prove(Int32(y) == y, by=bit_vector)
    prove(Int64(x) == x, by=bit_vector)

    prove(UInt8(Int8(x)) == UInt8(x), by=bit_vector)
    prove(Int8(UInt8(y)) == Int8(y), by=bit_vector)

    prove(UInt64(y) == y, by=bit_vector)  # FAILS
    prove(UInt8(x) == x, by=bit_vector)  # FAILS
    prove(Int8(y) == y, by=bit_vector)  # FAILS
