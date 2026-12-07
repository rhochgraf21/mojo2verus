# verus-test: exec_closures.rs::basic_test_0_args
# verus-expect: ok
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

    prove(f.requires())
    prove(implies(f.ensures(), goo()))
    f()
    prove(goo())
