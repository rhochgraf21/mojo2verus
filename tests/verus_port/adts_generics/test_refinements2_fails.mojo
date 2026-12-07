# verus-test: adts_generics.rs::test_refinements2_fails
# verus-expect: fail 1
@fieldwise_init
struct P[A: Copyable & Deinitable](Copyable):
    var a: Self.A


@spec
@opaque
def id[A: AnyType](a: A) -> A:
    return a


def fp(p: P[UInt64]):
    prove(p.a >= 0)
    var p2: P[UInt8] = P[UInt8](2)
    prove(id(p).a >= 0)
    prove(id(p2).a >= 1)  # FAILS
