# verus-test: nonlinear.rs::test_requires
# verus-expect: fail 1
@proof
def test(x: nat, y: nat, z: nat):
    prove(x * x + x == x * (x + 1), by=nonlinear, requires=x < 0xfff)  # FAILS
    prove(x * x + x == x * (x + 1))
