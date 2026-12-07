# verus-test: nonlinear.rs::test4_fails
# verus-expect: fail 1
# Verus `mul(x, z)` on u32 is the u32 product truncated to 32 bits: `UInt32(x * z)`.
@proof
def test4_fails(x: UInt32, y: UInt32, z: UInt32):
    prove(x * z == UInt32(x * z), by=nonlinear)  # FAILS
