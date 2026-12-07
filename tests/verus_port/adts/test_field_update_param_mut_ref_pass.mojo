# verus-test: adts.rs::test_field_update_param_mut_ref_pass
# verus-expect: ok
# `&mut T` -> a `mut` argument (`old(t)` / final `t`); struct update `..*old(t)` -> the remaining fields
# written out from `old(t)`; the `as usize` / `as i32` casts are in range by the requires.
# `foo(&mut t.s, 0)` -> `foo(t.s, 0)`.
@fieldwise_init
struct S(Copyable, Equatable):
    var a: UInt
    var b: Int32


@fieldwise_init
struct T(Copyable, Equatable):
    var s: S
    var c: Bool


@requires(s.a < 30 and v < 30)
@ensures(s == S(a=old(s).a + v, b=old(s).b))
def foo(mut s: S, v: UInt):
    s.a = s.a + v


def test():
    var t = T(s=S(a=12, b=12), c=False)
    foo(t.s, 0)
