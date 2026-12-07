# verus-test: exec_closures.rs::test_assert_not_ensures_fail_2_args
# verus-expect: fail 1
# Exec closures with requires/ensures are nested `def`s with `@requires`/`@ensures`; `f.requires((a,))` is
# `f.requires(a)`. `f.ensures((a,), r)` has no DSL builtin; it is written `f.ensures(a, r)` (a gap).
def testfn():
    @requires(x == y)
    @ensures(result == x)
    def f(x: UInt64, y: UInt64) -> UInt64:
        return y

    prove(not f.ensures(2, 2, 2))  # FAILS
