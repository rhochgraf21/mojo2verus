# verus-test: mut_refs_old.rs::old_in_body
# verus-expect: fail 2
# `x: (&mut u64, &mut u64)` (a tuple of mutable references) -> two `mut` arguments `x0`, `x1`; `*x.0` -> `x0`.
@requires(x == 0)
def test(mut x: UInt64):
    x = 5

    prove(x == 5)
    prove(old(x) == 0)


@requires(x == 0)
def test_fail(mut x: UInt64):
    x = 5

    prove(x == 5)
    prove(old(x) == 0)
    prove(False)  # FAILS


@requires(x0 == 0)
def test_field(mut x0: UInt64, mut x1: UInt64):
    x0 = 5

    prove(x0 == 5)
    prove(old(x0) == 0)


@requires(x0 == 0)
def test_field_fail(mut x0: UInt64, mut x1: UInt64):
    x0 = 5

    prove(x0 == 5)
    prove(old(x0) == 0)
    prove(False)  # FAILS
