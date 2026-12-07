# verus-test: mut_refs.rs::resolution_move_from_array_error2
# verus-expect: reject
# Moving a non-copy element out of an array: `X` is only `Movable`; `[X; 2]` -> `Array[X, 2]`.
@fieldwise_init
struct X(Movable):
    pass


def test_basic_move(t: Array[X, 2]):
    var r = t[0]
