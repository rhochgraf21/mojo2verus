# verus-test: nonlinear.rs::test3_fails
# verus-expect: fail 1
@proof
def test3_fails(x: int, y: int, z: int):
    prove(x * y == y * z, by=nonlinear)  # FAILS
