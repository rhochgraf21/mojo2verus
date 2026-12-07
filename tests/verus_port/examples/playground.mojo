# verus-test: examples/playground.rs
# verus-expect: ok
@fieldwise_init
struct S[A: Copyable & Deinitable](Copyable):
    var a: Self.A
    var b: Bool


@requires(a < 10)
@ensures(a == old(a) + 1)
def add1(mut a: UInt32):
    a = a + 1


def foo(s: S[UInt32]):
    var s2 = S[UInt32](5, False)
    add1(s2.a)
    prove(s2.a == 6)
    prove(s2.b == False)
    prove(s2 == S[UInt32](6, False))


def main():
    pass
