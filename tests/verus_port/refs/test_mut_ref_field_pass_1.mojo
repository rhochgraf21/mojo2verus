# verus-test: refs.rs::test_mut_ref_field_pass_1
# verus-expect: ok
@fieldwise_init
struct S(Copyable, Movable):
    var a: UInt32
    var b: Int32
    var c: Bool


@requires(a < 10)
@requires(b < 10)
@ensures(a == old(a) + 1)
@ensures(b == old(b) + 1)
def add1(mut a: UInt32, mut b: Int32):
    a = a + 1
    b = b + 1


def main():
    var s = S(a=5, b=-5, c=False)
    add1(s.a, s.b)
    prove(s == S(a=6, b=-4, c=False))
