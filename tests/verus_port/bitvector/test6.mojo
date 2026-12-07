# verus-test: bitvector.rs::test6
# verus-expect: ok
@proof
def test6(a: UInt64, b: UInt64, c: UInt64):
    prove(implies(a ^ b == a ^ c, b == c), by=bit_vector)
    prove(implies(a ^ b == a ^ c, b == c))
