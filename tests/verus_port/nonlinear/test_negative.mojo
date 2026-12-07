# verus-test: nonlinear.rs::test_negative
# verus-expect: fail 1
@proof
def test6(x: int, y: int, z: int):
    prove((x + y) * z == x * z + y * z, by=nonlinear)
    prove(False)  # FAILS
