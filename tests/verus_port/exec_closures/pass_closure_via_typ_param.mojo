# verus-test: exec_closures.rs::pass_closure_via_typ_param
# verus-expect: ok
# `T: Fn(u64) -> u64` is a `Some[def(UInt64) -> UInt64]` argument.
# Exec closures with requires/ensures are nested `def`s with `@requires`/`@ensures`; `f.requires((a,))` is
# `f.requires(a)`. `f.ensures((a,), r)` has no DSL builtin; it is written `f.ensures(a, r)` (a gap).
@requires(forall(Int, lambda x: implies(0 <= x and x < 5, t.requires(x))))
@requires(forall(Int, lambda x: forall(Int, lambda y: implies(t.ensures(x, y), y == x + 1))))
def f1(t: Some[def(UInt64) -> UInt64]):
    var ret = t(3)
    prove(ret == 4)


def f2():
    @requires(0 <= a and a < 5)
    @ensures(result == a + 1)
    def t(a: UInt64) -> UInt64:
        return a + 1

    f1(t)
