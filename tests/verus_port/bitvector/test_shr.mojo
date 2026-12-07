# verus-test: bitvector.rs::test_shr
# verus-expect: fail 3
def test_shr(x: UInt32, y: UInt16):
    prove(implies(x == y, (x >> 2) == (y >> 2)), by=bit_vector)
    prove(x >> 32 == y >> 16, by=bit_vector)
    prove(x >> 16 == y >> 16, by=bit_vector)  # FAILS

    prove(Int32(x >> 2) == (Int32(x) >> 2), by=bit_vector)  # FAILS
    prove((x >> 2) == (Int32(x) >> 2), by=bit_vector)  # FAILS

    prove((x >> 2) == x // 4, by=bit_vector)

    prove((y >> 2) == (UInt32(y) >> 2), by=bit_vector)
    prove((y >> 2) == (Int32(y) >> 2), by=bit_vector)
