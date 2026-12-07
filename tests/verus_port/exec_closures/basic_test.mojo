# verus-test: exec_closures.rs::basic_test
# verus-expect: ok
# Exec closures with requires/ensures are nested `def`s with `@requires`/`@ensures`; `f.requires((a,))` is
# `f.requires(a)`. `f.ensures((a,), r)` has no DSL builtin; it is written `f.ensures(a, r)` (a gap).
def testfn():
    @requires(y == 2)
    @ensures(result == 2)
    def f(y: UInt64) -> UInt64:
        return y

    prove(f.requires(2))
    prove(not f.ensures(2, 3))
    var t = f(2)
    prove(t == 2)
