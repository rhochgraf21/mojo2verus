# verus-test: adts.rs::test_field_update_1_pass
# verus-expect: ok
@fieldwise_init
struct S(Copyable, Equatable):
    var a: UInt
    var b: Int32


def test():
    var s = S(a=10, b=-10)
    s.a = s.a + 1
    s.b = s.b + 1
    prove(s.a == 11 and s.b == -9)
