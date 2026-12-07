# verus-test: bitvector.rs::test9
# verus-expect: ok
@proof
def test9(x: UInt32, y: UInt32):
    var max = ghost(UInt32(0xffffffff))
    prove(x >> 1 >= 0)
    prove(x & y <= max)
    prove(x | y >= 0)
    prove(x << y <= max)
    prove((~x) <= max)
