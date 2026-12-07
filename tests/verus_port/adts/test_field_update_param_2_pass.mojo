# verus-test: adts.rs::test_field_update_param_2_pass
# verus-expect: ok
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


@requires(t.s.a < 30 and v < 30)
@ensures(t == T(s=S(a=old(t).s.a + v, b=old(t).s.b), c=old(t).c))
def test(mut t: T, v: UInt):
    t.s.a = t.s.a + v
