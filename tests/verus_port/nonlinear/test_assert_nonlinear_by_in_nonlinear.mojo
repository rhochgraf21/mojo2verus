# verus-test: nonlinear.rs::test_assert_nonlinear_by_in_nonlinear
# verus-expect: reject
@proof
@nonlinear
@requires(x < 0xfff)
def test(x: UInt32):
    prove(x * x + x == x * (x + 1), by=nonlinear, requires=x < 0xfff)
    prove(x * x + x == x * (x + 1))
