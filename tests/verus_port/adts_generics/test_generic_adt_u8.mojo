# verus-test: adts_generics.rs::test_generic_adt_u8
# verus-expect: fail 1
@fieldwise_init
struct Thing[A: Copyable & Deinitable](Copyable):
    var a: Self.A


def two(v: Thing[UInt8]):
    prove(v.a >= 1)  # FAILS
