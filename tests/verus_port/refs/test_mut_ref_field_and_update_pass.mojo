# verus-test: refs.rs::test_mut_ref_field_and_update_pass
# verus-expect: ok
@fieldwise_init
struct S[A: Copyable & Deinitable](Copyable):
    var a: Self.A
    var b: Bool


@requires(a < 10)
@ensures(a == old(a) + 1)
@ensures(result == old(a))
def add1(mut a: UInt32) -> UInt32:
    a = a + 1
    return a - 1


def main():
    var s = S[UInt32](a=5, b=False)
    s.a = add1(s.a)
    prove(s == S[UInt32](a=5, b=False))
