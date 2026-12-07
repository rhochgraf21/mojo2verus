# verus-test: bitvector.rs::mod0_div0_consistency
# verus-expect: ok
def mod_0_div_0_consistency(x: UInt32, y: UInt32):
    prove(x % y == x % y, by=bit_vector)
    prove(x // y == x // y, by=bit_vector)
