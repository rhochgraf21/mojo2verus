# verus-test: bitvector.rs::test_shr_signed
# verus-expect: fail 5
# Verus's `-(e as i64)` keeps the cast inside the negation: `-Int64(e)`.
def test_shr_signed(x: Int32, y: Int16, z: Int32):
    prove(implies(x & 0x3 == 0, (x >> 2) * 4 == x), by=bit_vector)
    prove(x >> 2 == (Int64(UInt64(x) // 4) if x > 0 else -Int64((UInt64(-x) + 3) // 4)), by=bit_vector)

    prove(implies(x == y, (x >> 2) == (y >> 2)), by=bit_vector)
    prove(x >> 32 == y >> 16, by=bit_vector)  # FAILS
    prove(y >> 16 == 0 or y >> 16 == -1, by=bit_vector)
    prove(x >> 16 == y >> 16, by=bit_vector)  # FAILS

    prove(UInt32(x >> 2) == (UInt32(x) >> 2), by=bit_vector)  # FAILS
    prove((x >> 2) == (UInt32(x) >> 2), by=bit_vector)  # FAILS

    prove((y >> 2) == (UInt32(y) >> 2), by=bit_vector)  # FAILS
    prove((y >> 2) == (Int32(y) >> 2), by=bit_vector)


def test_shr_shift_is_signed_but_still_nonnegative(x: Int32, z: Int32):
    prove(implies(z == 2, implies(x & 0x3 == 0, (x >> UInt32(z)) * 4 == x)), by=bit_vector)
    prove(implies(z == 2, implies(x & 0x3 == 0, (x >> z) * 4 == x)))  # normal solver, not bit-vector
