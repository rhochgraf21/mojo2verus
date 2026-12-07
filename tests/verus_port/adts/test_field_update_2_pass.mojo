# verus-test: adts.rs::test_field_update_2_pass
# verus-expect: ok
@fieldwise_init
struct S(Copyable, Equatable):
    var a: UInt
    var b: Int32


@fieldwise_init
struct T(Copyable, Equatable):
    var s: S
    var c: Bool


def test():
    var t = T(s=S(a=10, b=-10), c=False)
    t.s.a = t.s.a + 1
    t.s.b = t.s.b + 1
    prove(t == T(s=S(a=11, b=-9), c=False))
