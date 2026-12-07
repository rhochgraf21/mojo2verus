# verus-test: exec_closures.rs::return_unit
# verus-expect: ok
# Exec closures with requires/ensures are nested `def`s with `@requires`/`@ensures`; `f.requires((a,))` is
# `f.requires(a)`. `f.ensures((a,), r)` has no DSL builtin; it is written `f.ensures(a, r)` (a gap).
def test():
    def f(x: UInt64):
        pass

    def f1(x: UInt64):
        return

    @ensures(False)
    def g(x: UInt64):
        assume(False)

    prove(implies(g.ensures(2), False))
