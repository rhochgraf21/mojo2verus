# verus-test: adts.rs::test_mut_ref_fields_generic_adt_nested
# verus-expect: fail 2
# `&mut t.a.j` -> passing the field to a `mut` argument; `==` on structs in specs is structural.
@fieldwise_init
struct X(Copyable, Equatable):
    var i: UInt8
    var j: UInt8


@fieldwise_init
struct Y(Copyable, Equatable):
    var i: UInt8
    var j: UInt8


@fieldwise_init
struct Pair[A: Copyable & Deinitable, B: Copyable & Deinitable](Copyable):
    var a: Self.A
    var b: Self.B


def mutate_int(mut i: UInt8):
    pass


def test1():
    var t = Pair[X, Y](a=X(i=10, j=8), b=Y(i=100, j=100))
    mutate_int(t.a.j)


@requires(i == 19)
@ensures(i == 30)
def mutate_int_2(mut i: UInt8):
    i = 30


def test2():
    var t = Pair[X, Y](a=X(i=10, j=19), b=Y(i=100, j=100))
    mutate_int_2(t.a.j)
    prove(t == Pair[X, Y](a=X(i=10, j=30), b=Y(i=100, j=100)))


def test3():
    var t = Pair[X, Y](a=X(i=10, j=19), b=Y(i=100, j=100))
    mutate_int_2(t.a.j)
    prove(t == Pair[X, Y](a=X(i=10, j=30), b=Y(i=100, j=100)))
    prove(False)  # FAILS


def test4():
    var t = Pair[X, Y](a=X(i=10, j=19), b=Y(i=100, j=100))
    mutate_int_2(t.a.i)  # FAILS
