# verus-test: adts_opaque.rs::test_transparent_struct_1
# verus-expect: ok
# Modules `M1`/`M2` collapsed into one Mojo file (no inline modules); `Car`/`get_passengers` from the shared
# M1 prelude are kept; `nat` field -> `UInt`.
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


def test_transparent_struct_1():
    prove(Bike(hard_tail=True).hard_tail)
