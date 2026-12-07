# verus-test: adts_opaque.rs::test_opaque_struct_1
# verus-expect: ok
# Modules `M1`/`M2` collapsed into one Mojo file (no inline modules), so `closed` has no effect; `nat` field ->
# `UInt`.
@fieldwise_init
struct Car(Copyable):
    var passengers: UInt
    var four_doors: Bool


@spec
def get_passengers(c: Car) -> nat:
    return c.passengers


@fieldwise_init
struct Bike(Copyable):
    var hard_tail: Bool


@requires(get_passengers(c) == 12)
def test_opaque_struct_1(c: Car):
    prove(get_passengers(c) == 12)
