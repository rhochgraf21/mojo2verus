# verus-test: std.rs::binary_op_of_refs
# verus-expect: fail 1
# Mojo shifts take the same type on both sides: `UInt8(s)` is the identity for s < 8 (and s < 32
# fits too), so the shift-width obligation is the one Verus checks.
def test_bitwise(x: UInt32, y: Int32, b: Bool):
    var y1 = x & 0x7F
    var y2 = 0x7F | x
    var y3 = y ^ y
    prove(y1 == x & 0x7F)
    prove(y2 == 0x7F | x)
    prove(y3 == y ^ y)
    var b1 = b & True
    var b2 = False | b
    var b3 = b ^ b
    prove(b1 == b)
    prove(b2 == b)
    prove(b3 == False)


@requires(s < 8)
def test_shift(x: UInt8, s: UInt32):
    var y1 = x << UInt8(s)
    var y2 = x >> UInt8(s)
    prove(y1 == x << UInt8(s))
    prove(y2 == x >> UInt8(s))


@requires(s < 32)
def test_shift_fails(x: UInt8, s: UInt32):
    var y = x << UInt8(s)  # FAILS
