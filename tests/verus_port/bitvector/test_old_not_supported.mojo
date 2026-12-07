# verus-test: bitvector.rs::test_old_not_supported
# verus-expect: reject
@requires(x == 0)
def nonlinear(mut x: UInt64):
    x = 5
    prove(x == 0 and old(x) == 5, by=bit_vector)
