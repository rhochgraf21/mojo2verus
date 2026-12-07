# verus-test: adts_generics.rs::test_refinements1_fail
# verus-expect: fail 1
@fieldwise_init
struct X(Copyable):
    var u: UInt64


def aa[A: Copyable & Deinitable](var a: A) -> A:
    return a^


@spec
@opaque
def id[A: AnyType](a: A) -> A:
    return a


def f() -> X:
    var x = X(3)
    var y = aa(x^)
    prove(id(y.u) >= 1)  # FAILS
    prove(y.u >= 0)
    return y^
