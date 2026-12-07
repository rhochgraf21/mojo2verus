# verus-test: adts.rs::test_mut_complex_arg
# verus-expect: ok
@fieldwise_init
struct Value(Copyable):
    var v: UInt64


@requires(a < 10)
@ensures(result == a + 1)
def add1(a: UInt64) -> UInt64:
    return a + 1


def test0():
    var v = Value(2)
    v.v = add1(v.v)
    prove(v.v == 3)
