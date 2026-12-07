# verus-test: examples/generics.rs
# verus-expect: ok
def main():
    pass


@spec
def f[A: AnyType](a1: A, a2: A) -> Bool:
    return True


@spec
def id[A: AnyType, B: AnyType](a: A, b: B, c: A) -> A:
    return a


@requires(f(a, c))
@ensures(f(result, a))
def id_exec[A: Copyable, B: Copyable](a: A, b: B, c: A) -> A:
    return a.copy()


@spec
def id_int(i: int) -> int:
    return id(i, True, 10)


@spec
def id_u64(i: UInt64) -> UInt64:
    return id(i, True, UInt64(10))


@ensures(f(result, id_u64(i)))
def id_u64_exec(i: UInt64) -> UInt64:
    return id_exec(i, True, UInt64(10))


@fieldwise_init
struct S[A: Copyable & Deinitable](Copyable):
    var n: Self.A


@spec
def s_property[B: Copyable & Deinitable](s: S[B]) -> int:
    return 7


@spec
def id_s(s: S[int]) -> S[int]:
    return id(s, True, s)


@proof
def s_prop1(x: S[int], y: S[int]):
    prove(s_property[int](x) == s_property[int](y))


@proof
def s_prop2[C: Copyable & Deinitable](x: S[C], y: S[C]):
    prove(s_property[C](x) == s_property[C](y))


@spec
@opaque
def g[A: AnyType](a: A) -> A:
    return a


@proof
def test_g1(u: UInt8):
    reveal(g[UInt8])
    prove(g(u) == u)


@proof
def test_g2(u: UInt8):
    prove(g(u) < 256)
