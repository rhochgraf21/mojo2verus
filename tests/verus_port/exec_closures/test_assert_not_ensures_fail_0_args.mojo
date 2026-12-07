# verus-test: exec_closures.rs::test_assert_not_ensures_fail_0_args
# verus-expect: fail 1
# Exec closures with requires/ensures are nested `def`s with `@requires`/`@ensures`; `f.requires((a,))` is
# `f.requires(a)`. `f.ensures((a,), r)` has no DSL builtin; it is written `f.ensures(a, r)` (a gap).
# `uninterp spec fn goo() -> bool` is an opaque spec function that is never revealed (Mojo has no
# uninterpreted spec functions; an opaque body is invisible to every proof here).
@spec
@opaque
def goo() -> Bool:
    return True


def testfn():
    @ensures(goo())
    def f():
        assume(goo())

    prove(not f.ensures())  # FAILS
