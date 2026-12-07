# verus-test: adts.rs::test_field_update_1_call_pass
# verus-expect: ok
@fieldwise_init
struct S(Copyable, Equatable):
    var a: UInt
    var b: Int32


@requires(a < 30)
@ensures(result == a + 1)
def add1(a: Int32) -> Int32:
    return a + 1


def test():
    var s = S(a=10, b=-10)
    s.a = s.a + 1
    s.b = add1(s.b)
    prove(s.a == 11)
    prove(s.b == -9)
