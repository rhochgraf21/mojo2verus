# verus-test: bitvector.rs::test_eq_ineq
# verus-expect: fail 2
def test_eq(x: UInt8, y: Int8):
    prove(implies(x == UInt8(y), y == x), by=bit_vector)  # FAILS


def test_ineq(x: UInt8, y: Int8, z: UInt8):
    prove(implies(y == -5, x >= y), by=bit_vector)
    prove(implies(x >= UInt8(y), x >= y), by=bit_vector)
    prove(x >= Int8(x), by=bit_vector)

    prove(implies(x >= Int8(z), x >= z), by=bit_vector)  # FAILS
