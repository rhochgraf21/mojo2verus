# verus-test: bitvector.rs::bitvector_ineq_different_bitwidth
# verus-expect: fail 1
@proof
def test():
    var b = ghost(UInt8(5))

    prove(b >= UInt64(3), by=bit_vector, requires=(b == 5,))


@proof
def test2():
    var b = ghost(UInt8(5))

    prove(UInt64(3) <= b, by=bit_vector, requires=(b == 5,))


@proof
def test3():
    var b = ghost(UInt8(5))

    prove(b <= UInt64(3), by=bit_vector, requires=(b == 5,))  # FAILS
