# verus-test: mut_refs_old.rs::test_assert_by
# verus-expect: fail 3
# `assert(e) by { }` (empty proof block) -> `prove(e)`.
@requires(x == 0)
def test1_assert_by(mut x: UInt64):
    x = 1
    prove(old(x) == 1)  # FAILS


@requires(x == 0)
def test2_assert_by(mut x: UInt64):
    x = 1
    prove(x == 0)  # FAILS


@requires(x == 0)
def test3_assert_by(mut x: UInt64):
    x = 1
    prove(old(x) == 0 and x == 1)
    prove(False)  # FAILS
