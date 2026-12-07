# verus-test: bitvector.rs::test_shl
# verus-expect: fail 4
def test_shl(x: UInt32, y: UInt16):
    prove(implies(x == y, (x << 2) == (y << 2)), by=bit_vector)  # FAILS
    prove((x << 32) == (y << 32), by=bit_vector)

    prove(Int32(x << 2) == (Int32(x) << 2), by=bit_vector)
    prove((x << 2) == (Int32(x) << 2), by=bit_vector)  # FAILS

    prove((x << 2) == x * 4, by=bit_vector)  # FAILS
    prove((UInt64(x) << 2) == x * 4, by=bit_vector)

    prove((y << 2) == y * 4, by=bit_vector)  # FAILS
    prove((UInt64(y) << 2) == y * 4, by=bit_vector)

    prove((y << 2) == UInt16(UInt32(y) << 2), by=bit_vector)
    prove((y << 2) == UInt16(Int32(y) << 2), by=bit_vector)
