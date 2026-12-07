# verus-test: nonlinear.rs::test6
# verus-expect: ok
# Verus `add`/`mul` on u32 are the u32 operations truncated to 32 bits: `UInt32(a + b)`, `UInt32(a * b)`.
@proof
@requires(x < 0xfff)
def test6(x: UInt32, y: UInt32, z: UInt32):
    prove(UInt32(UInt32(x * x) + x) == UInt32(x * UInt32(x + 1)), by=nonlinear, requires=x < 0xfff)
    prove(UInt32(UInt32(x * x) + x) == UInt32(x * UInt32(x + 1)))

    prove(UInt32(x * y) == UInt32(y * x), by=nonlinear)
    prove(UInt32(x * y) == UInt32(y * x))
