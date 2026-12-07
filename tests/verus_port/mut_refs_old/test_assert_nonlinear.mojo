# verus-test: mut_refs_old.rs::test_assert_nonlinear
# verus-expect: reject
@requires(x == 0)
def nonlinear(mut x: UInt64):
    x = 5
    prove(x == 0 and old(x) == 5, by=nonlinear)


def nonlinear2(mut x: UInt64):
    prove(x == 0 and old(x) == 5, by=nonlinear, requires=(x == 0 and old(x) == 5,))
