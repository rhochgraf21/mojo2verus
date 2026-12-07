# verus-test: generics.rs::const_generic_bool
# verus-expect: fail 2
# `struct S<A, const B: bool>(A)` (external_body) -> a Mojo struct with comptime parameters;
# the unused external_body `get` is omitted.
@fieldwise_init
struct S[A: Copyable & Deinitable, B: Bool](Copyable):
    var a: Self.A

    @spec
    def s_b(self) -> Bool:
        return Self.B


@spec
def f[B: Bool]() -> Bool:
    return B


@spec
def g[B: Bool]() -> Bool:
    return f[B]()


@proof
def h():
    var x = ghost(g[True]())
    prove(x == True)


@proof
def h2():
    var x = ghost(g[True]())
    prove(x == False)  # FAILS


def test_s_b(s: S[UInt8, True]):
    prove(s.s_b() == True)


def test_s_b2(s: S[UInt8, True]):
    prove(s.s_b() == False)  # FAILS
