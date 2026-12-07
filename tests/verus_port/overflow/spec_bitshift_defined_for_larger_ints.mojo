# verus-test: overflow.rs::spec_bitshift_defined_for_larger_ints
# verus-expect: ok
def test():
    # Unlike Rust, Z3's bitvector reasoning allows the right-hand side to be out-of-range
    prove(UInt8(1) >> UInt8(20) == UInt8(0), by=bit_vector)
