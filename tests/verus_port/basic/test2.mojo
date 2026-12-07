# verus-test: basic.rs::test2
# verus-expect: ok
# Verus `uninterp spec fn` -> bodyless @trusted @spec; exec fn with `int` params -> @proof def.
@spec
@trusted
def f(i: int, j: int) -> Bool:
    ...


@proof
def test2(b: Bool, x: int, y: int, z: int):
    prove(b or not b)

    assume(b)
    prove(b)

    prove(implies(x == y, f(x, y) == f(y, x)))

    prove(x + y == y + x)

    assume(x <= y and y <= z)
    prove(x <= z)
