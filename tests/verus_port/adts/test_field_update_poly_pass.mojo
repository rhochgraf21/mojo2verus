# verus-test: adts.rs::test_field_update_poly_pass
# verus-expect: ok
@fieldwise_init
struct S[A: Copyable & Deinitable](Copyable):
    var a: Self.A
    var b: Int32


def test():
    var s: S[UInt] = S[UInt](a=10, b=-10)
    s.a = s.a + 1
    s.b = s.b + 1
    prove(s.a == 11 and s.b == -9)
