# verus-test: bitvector.rs::test_casting_to_higher_width_issue386
# verus-expect: fail 1
# Typed proof-mode locals are `ghost(...)` values of the stated width.
@proof
def test():
    var b = ghost(UInt8(20))
    var w = ghost(UInt64(20))

    prove(UInt64(b) == w, by=bit_vector, requires=(b == 20 and w == 20,))


@proof
def test2():
    var b = ghost(UInt8(20))
    var w = ghost(UInt64(276))

    prove(UInt64(b) == w, by=bit_vector, requires=(b == 20 and w == 276,))  # FAILS
