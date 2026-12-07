# verus-test: overflow.rs::spec_bitshift_negative
# verus-expect: reject
def test():
    prove(Int8(1) >> Int8(-1) == Int8(0), by=bit_vector)  # FAILS
