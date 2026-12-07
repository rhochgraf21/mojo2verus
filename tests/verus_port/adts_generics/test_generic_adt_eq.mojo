# verus-test: adts_generics.rs::test_generic_adt_eq
# verus-expect: fail 1
@fieldwise_init
struct Thing[A: Copyable & Deinitable](Copyable):
    var a: Self.A


def one(v: UInt64):
    var t1 = Thing[UInt64](v)
    var t2 = Thing[UInt64](v)
    var a1: UInt64 = t1.a
    var a2: UInt64 = t2.a
    prove(a1 == a2)
    prove(a1 != a2)  # FAILS
