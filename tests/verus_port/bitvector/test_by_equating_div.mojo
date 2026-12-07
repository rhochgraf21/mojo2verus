# verus-test: bitvector.rs::test_by_equating_div
# verus-expect: ok
# `(a as int) / (b as int)`: spec ints are mathematical; all operands are non-negative here, so Verus's
# Euclidean `/` and Mojo's floor `//` agree.
def test_div(au: UInt8, au2: UInt8, bu: UInt8, bu2: UInt8, ai: Int8, ai2: Int8, bi: Int8, bi2: Int8, x: UInt32, y: UInt32):
    prove(implies(y != 0, implies(ai == x and bi == y, ai // bi == x // y)), by=bit_vector)
    prove(implies(y != 0, implies(ai == x and bu == y, ai // bu == x // y)), by=bit_vector)
    prove(implies(y != 0, implies(au == x and bi == y, au // bi == x // y)), by=bit_vector)
    prove(implies(y != 0, implies(au == x and bu == y, au // bu == x // y)), by=bit_vector)
    prove(implies(y != 0, implies(ai == x and (bi + bi2) == y, ai // (bi + bi2) == x // y)), by=bit_vector)
    prove(implies(y != 0, implies(ai == x and (bu + bu2) == y, ai // (bu + bu2) == x // y)), by=bit_vector)
    prove(implies(y != 0, implies(au == x and (bi + bi2) == y, au // (bi + bi2) == x // y)), by=bit_vector)
    prove(implies(y != 0, implies(au == x and (bu + bu2) == y, au // (bu + bu2) == x // y)), by=bit_vector)
    prove(implies(y != 0, implies((ai + ai2) == x and bi == y, (ai + ai2) // bi == x // y)), by=bit_vector)
    prove(implies(y != 0, implies((ai + ai2) == x and bu == y, (ai + ai2) // bu == x // y)), by=bit_vector)
    prove(implies(y != 0, implies((au + au2) == x and bi == y, (au + au2) // bi == x // y)), by=bit_vector)
    prove(implies(y != 0, implies((au + au2) == x and bu == y, (au + au2) // bu == x // y)), by=bit_vector)
