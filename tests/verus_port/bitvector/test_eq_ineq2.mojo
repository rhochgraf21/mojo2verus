# verus-test: bitvector.rs::test_eq_ineq2
# verus-expect: fail 6
# `p <== q` is `implies(q, p)`.
def test_comparisons(a: UInt32, b: Int32):
    prove(iff(a < b, (b & Int32(-0x80000000) == 0) and (a < UInt32(b))), by=bit_vector)
    prove(implies(a < b, a < UInt32(b)), by=bit_vector)
    prove(implies(a < UInt32(b), a < b), by=bit_vector)  # FAILS
    prove(iff(a < b, Int64(a) < b), by=bit_vector)

    prove(iff(a > b, (b & Int32(-0x80000000) != 0) or (a > UInt32(b))), by=bit_vector)
    prove(implies(a > b, a > UInt32(b)), by=bit_vector)  # FAILS
    prove(implies(a > UInt32(b), a > b), by=bit_vector)
    prove(iff(a > b, Int64(a) > b), by=bit_vector)


def test_comparisons_2(a: UInt32, b: Int64):
    prove(iff(a < b, (b & Int64(-0x8000000000000000) == 0) and (UInt64(a) < UInt64(b))), by=bit_vector)
    prove(implies(a < b, a < UInt64(b)), by=bit_vector)
    prove(implies(a < UInt64(b), a < b), by=bit_vector)  # FAILS
    prove(iff(a < b, Int128(a) < b), by=bit_vector)

    prove(iff(a > b, (b & Int64(-0x8000000000000000) != 0) or (UInt64(a) > UInt64(b))), by=bit_vector)
    prove(implies(a > b, a > UInt64(b)), by=bit_vector)  # FAILS
    prove(implies(a > UInt64(b), a > b), by=bit_vector)
    prove(iff(a > b, Int128(a) > b), by=bit_vector)


def test_comparisons_3(a: UInt32, b: Int16):
    prove(iff(a < b, (b & Int16(-0x8000) == 0) and (a < UInt16(b))), by=bit_vector)
    prove(implies(a < b, a < UInt16(b)), by=bit_vector)
    prove(implies(a < UInt16(b), a < b), by=bit_vector)  # FAILS
    prove(iff(a < b, Int64(a) < Int64(b)), by=bit_vector)

    prove(iff(a > b, (b & Int16(-0x8000) != 0) or (a > UInt16(b))), by=bit_vector)
    prove(implies(a > b, a > UInt16(b)), by=bit_vector)  # FAILS
    prove(implies(a > UInt16(b), a > b), by=bit_vector)
    prove(iff(a > b, Int64(a) > b), by=bit_vector)
