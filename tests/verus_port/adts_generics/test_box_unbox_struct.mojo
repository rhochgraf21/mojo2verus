# verus-test: adts_generics.rs::test_box_unbox_struct
# verus-expect: ok
@fieldwise_init
struct Thing[A: Copyable & Deinitable](Copyable):
    var a: Self.A


@proof
def one(v: int):
    var t1 = ghost(Thing[int](v))
    var t2 = ghost(Thing[int](v))
    var a = ghost(t2.a)


def two(v: Thing[UInt8]):
    prove(v.a >= 0)
