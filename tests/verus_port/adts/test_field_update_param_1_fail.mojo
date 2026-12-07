# verus-test: adts.rs::test_field_update_param_1_fail
# verus-expect: fail 1
# `&mut T` -> a `mut` argument (`old(t)` / final `t`); struct update `..*old(t)` -> the remaining fields
# written out from `old(t)`; the `as usize` / `as i32` casts are in range by the requires.
@fieldwise_init
struct S(Copyable, Equatable):
    var a: UInt
    var b: Int32


@fieldwise_init
struct T(Copyable, Equatable):
    var s: S
    var c: Bool


@requires(t.s.a < 30)
@requires(t.s.b < 30)
@ensures(t == T(s=S(a=old(t).s.a + 1, b=old(t).s.b + 1), c=old(t).c))
def test(mut t: T):
    t.s.a = t.s.a + 1
    t.s.b = t.s.b + 1
    prove(False)  # FAILS
