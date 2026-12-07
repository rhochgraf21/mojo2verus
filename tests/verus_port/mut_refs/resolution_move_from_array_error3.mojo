# verus-test: mut_refs.rs::resolution_move_from_array_error3
# verus-expect: reject
# Struct update `Pair { a: X{}, .. t[0] }` -> `Pair(a=X(), b=t[0].b)` (moves the non-copy field `b` out of
# the array element).
@fieldwise_init
struct X(Movable):
    pass


@fieldwise_init
struct Pair[A: Movable & Deinitable, B: Movable & Deinitable](Movable):
    var a: Self.A
    var b: Self.B


def test_ctor_move(t: Array[Pair[X, X], 2]):
    var r = Pair(a=X(), b=t[0].b)
