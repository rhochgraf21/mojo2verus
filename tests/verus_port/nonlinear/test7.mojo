# verus-test: nonlinear.rs::test7
# verus-expect: ok
@proof
def test6(x: int, y: int, z: int):
    prove((x + y) * z == x * z + y * z, by=nonlinear)
    prove((x + y) * z == x * z + y * z)

    prove((x - y) * z == x * z - y * z, by=nonlinear)
    prove((x - y) * z == x * z - y * z)
