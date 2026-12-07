# verus-test: bitvector.rs::test_by_equating_shl
# verus-expect: ok
def test_shl(au8: UInt8, au16: UInt16, bu8: UInt8, bu16: UInt16, ai8: Int8, ai16: Int16, x: Int32, y: UInt32):
    prove(implies(ai8 == x and bu8 == y, (ai8 << bu8) == Int8(x << y)), by=bit_vector)
    prove(implies(au8 == x and bu8 == y, (au8 << bu8) == UInt8(x << y)), by=bit_vector)
    prove(implies(ai8 == x and bu16 == y, (ai8 << bu16) == Int8(x << y)), by=bit_vector)
    prove(implies(au8 == x and bu16 == y, (au8 << bu16) == UInt8(x << y)), by=bit_vector)
    prove(implies(ai16 == x and bu8 == y, (ai16 << bu8) == Int16(x << y)), by=bit_vector)
    prove(implies(au16 == x and bu8 == y, (au16 << bu8) == UInt16(x << y)), by=bit_vector)
