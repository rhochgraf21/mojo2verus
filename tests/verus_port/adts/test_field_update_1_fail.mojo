# verus-test: adts.rs::test_field_update_1_fail
# verus-expect: fail 1
@fieldwise_init
struct S(Copyable, Equatable):
    var a: UInt
    var b: Int32


def test():
    var s = S(a=10, b=-10)
    s.a = s.a + 1
    s.b = s.b + 1
    prove(False)  # FAILS
