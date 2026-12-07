# verus-test: nonlinear.rs::test5
# verus-expect: ok
# Verus `mul(x, z)` on u32 is the u32 product truncated to 32 bits: `UInt32(x * z)`.
# The helper asserts inside the original `by(nonlinear_arith) requires ... { ... }` block have no
# counterpart (prove(by=nonlinear) has no body); the obligation and its requires are kept.
@proof
@requires(x <= 0xffff and y <= 0xffff and z <= 0xffff)
def test5_bound_checking(x: UInt32, y: UInt32, z: UInt32):
    prove(x * z == UInt32(x * z), by=nonlinear, requires=(x <= 0xffff, z <= 0xffff))
    prove(x * z == UInt32(x * z))

    prove(y * z == UInt32(y * z), by=nonlinear, requires=(y <= 0xffff, z <= 0xffff))
    prove(y * z == UInt32(y * z))
