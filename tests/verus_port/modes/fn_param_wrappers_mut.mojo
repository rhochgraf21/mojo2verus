# verus-test: modes.rs::fn_param_wrappers_mut
# verus-expect: fail 1
# `struct S(int)` used only as a tracked value -> a `@ghost` token struct (affine: no
# `@explicit_destroy`) with ghost field `v` for `.0`. `Tracked(t): Tracked<&mut S>` -> `mut t: S`;
# `Tracked(t1): Tracked<S>` -> `var t1: S`; `let tracked mut t2 = t1` -> `var t2 = t1^`;
# `test1(Tracked(&mut t2))` -> `test1(t2)`. `*final(t) == *old(t)` is `t.v == old(t).v` (S has one field).
@ghost
struct S(Movable):
    var v: Int

    @ensures(self.v == v)
    def __init__(out self, v: Int):
        self.v = v


@requires(old(t).v > 100)
@ensures(t.v == old(t).v)
def test1(mut t: S):
    pass


def test2(var t1: S):
    assume(t1.v > 100)
    var t2 = t1^
    test1(t2)
    prove(t2.v > 100)


def test3(var t1: S):
    assume(t1.v > 100)
    var t2 = t1^
    test1(t2)
    prove(t2.v > 101)  # FAILS
