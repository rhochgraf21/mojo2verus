# verus-test: adts_generics.rs::test_out_of_order
# verus-expect: ok
@fieldwise_init
struct XY(Copyable):
    var tz: TZ


@fieldwise_init
struct TZ(Copyable):
    var p: Tuple[UInt64, UInt64]
