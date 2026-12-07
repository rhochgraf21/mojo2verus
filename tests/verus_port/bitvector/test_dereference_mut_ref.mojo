# verus-test: bitvector.rs::test_dereference_mut_ref
# verus-expect: fail 1
# `x: &mut u64` is a `mut` argument; `*x` is `x`.
def nonlinear_test(mut x: UInt64):
    x = 0

    prove(x == 0, by=bit_vector, requires=(x == 0,))


def nonlinear_test2(mut x: UInt64):
    x = 0

    prove(x == 1, by=bit_vector, requires=(x == 0,))  # FAILS
