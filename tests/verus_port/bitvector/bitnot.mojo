# verus-test: bitvector.rs::bitnot
# verus-expect: fail 2
def test_bitnot_unsigned(x: UInt32, y: UInt64):
    prove(implies(x == y, (~x) == (~y)), by=bit_vector)  # FAILS
    prove(implies(x == y, (UInt64(~x) ^ 0xffffffff00000000) == (~y)), by=bit_vector)
    prove((~y) == 0xffffffffffffffff - y, by=bit_vector)


def test_bitnot_signed(x: Int32, y: Int64):
    prove(implies(x == y, (~x) == (~y)), by=bit_vector)
    prove((~y) == (-1) - y, by=bit_vector)
    prove(~Int32(0xffff) == -0x10000, by=bit_vector)


def test_bitnot_signed_unsigned(a: UInt32, b: Int32):
    prove(implies(a == UInt32(b), ~a == UInt32(~b)), by=bit_vector)
    prove(implies(a == UInt32(b), ~a == (~b)), by=bit_vector)  # FAILS
