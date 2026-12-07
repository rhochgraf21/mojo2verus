# verus-test: exec_closures.rs::basic_test_2_args
# verus-expect: ok
# Exec closures with requires/ensures are nested `def`s with `@requires`/`@ensures`; `f.requires((a,))` is
# `f.requires(a)`. `f.ensures((a,), r)` has no DSL builtin; it is written `f.ensures(a, r)` (a gap).
def testfn():
    @requires(x == y)
    @ensures(result == x)
    def f(x: UInt64, y: UInt64) -> UInt64:
        return y

    prove(f.requires(5, 5))
    prove(not f.ensures(2, 2, 3))
    var t = f(8, 8)
    prove(t == 8)
