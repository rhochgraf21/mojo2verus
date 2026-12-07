# verus-test: basic.rs::test2_fails
# verus-expect: fail 1
# exec fn with `int` params -> @proof def.
@proof
def test2(b: Bool, x: int, y: int, z: int):
    assume(x <= y and y <= z)
    prove(x < z)  # FAILS
