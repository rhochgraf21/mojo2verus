# verus-test: nonlinear.rs::test_requires_no_block
# verus-expect: ok
# `let (b1, b2) = if ... { (a1, a2) } else { (a2, a1) }` is a ghost tuple `b` with `b[0]`, `b[1]`.
@proof
def test6(a1: int, a2: int):
    var b = ghost((a1, a2) if a1 <= a2 else (a2, a1))
    prove(b[0] <= b[1], by=nonlinear, requires=b[0] <= b[1])
