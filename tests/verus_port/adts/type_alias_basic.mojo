# verus-test: adts.rs::type_alias_basic
# verus-expect: ok
# `type Y<T> = Bar<T>` -> `comptime Y[T: ...] = Bar[T]`; `equal(a, b)` -> `==` in specs.
@fieldwise_init
struct Foo(Copyable):
    var u: UInt64


comptime X = Foo


@requires(x.u == 5)
def test1(x: X):
    var u = x.u
    prove(u == 5)


@fieldwise_init
struct Bar[T: Copyable & Deinitable](Copyable):
    var u: Self.T


comptime Y[T: Copyable & Deinitable] = Bar[T]


@requires(x.u == t)
def test2[T: Copyable & Deinitable](x: Y[T], t: T):
    var u = x.u.copy()
    prove(u == t)


@requires(x.u == t)
def test3[S: Copyable & Deinitable](x: Y[S], t: S):
    var u = x.u.copy()
    prove(u == t)


@requires(x.u == 5)
def test4[T: AnyType](x: Y[UInt64]):
    var u = x.u
    prove(u == 5)


@requires(x.u == b)
def test5(x: Y[Bar[UInt64]], b: Bar[UInt64]):
    var u = x.u.copy()
    prove(u == b)
