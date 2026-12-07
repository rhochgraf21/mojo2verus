# verus-test: bitvector.rs::div0_underspecified
# verus-expect: fail 3
def div_0_underspecified(x: UInt32, y: UInt32):
    prove(UInt32(0) // y == 0, by=bit_vector)  # FAILS
    prove(implies(y != 0, UInt32(0) // y == 0), by=bit_vector)

    prove(y // y == 1, by=bit_vector)  # FAILS
    prove(implies(y != 0, y // y == 1), by=bit_vector)

    prove(implies(x == 0 and y == 0, x // y == 0xffffffff), by=bit_vector)  # FAILS
