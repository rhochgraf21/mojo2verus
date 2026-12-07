# verus-test: bitvector.rs::test_shl_signed
# verus-expect: fail 4
def test_shl_signed(x: Int32, y: Int16, z: Int32):
    prove(implies(x & Int32(UInt32(0xff000000)) == 0, (x << 2) == x * 4), by=bit_vector)
    prove((x << 2) == Int32(x * 4), by=bit_vector)

    prove(implies(x == y, (x << 2) == (y << 2)), by=bit_vector)  # FAILS
    prove((x << 32) == (y << 32), by=bit_vector)

    prove(UInt32(x << 2) == (UInt32(x) << 2), by=bit_vector)

    prove((x << 2) == (y << 2), by=bit_vector)  # FAILS
    prove((x << 2) == (UInt32(x) << 2), by=bit_vector)  # FAILS
    prove((x << 2) == x * 4, by=bit_vector)  # FAILS
    prove((Int64(x) << 2) == x * 4, by=bit_vector)

    prove((y << 2) == Int16(UInt32(y) << 2), by=bit_vector)
    prove((y << 2) == Int16(Int32(y) << 2), by=bit_vector)


def test_shl_shift_is_signed_but_still_nonnegative(x: Int32, z: Int32):
    prove(implies(z == 2, x << UInt32(z) == Int32(x * 4)), by=bit_vector)
    prove(implies(z == 2, x << z == Int32(x * 4)))  # normal solver, not bit-vector
