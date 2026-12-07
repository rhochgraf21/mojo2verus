# verus-test: adts.rs::test_enum_1
# verus-expect: ok
# Rust `int` fields/params of the exec structs -> `Int` (Mojo structs cannot hold spec `int`s);
# the `mod M` with a private `Car` is omitted (Mojo has no inline modules).
# `enum Vehicle { Car(Car), Train(bool) }` -> `Variant[Car, Bool]`.
from std.utils import Variant


@fieldwise_init
struct Car(Copyable, Equatable):
    var four_doors: Bool
    var passengers: Int


@fieldwise_init
struct CompactCar(Copyable, Equatable):
    var four_doors: Bool
    var passengers: UInt8


comptime Vehicle = Variant[Car, Bool]


@proof
def test_enum_1(passengers: Int):
    var t = ghost(Vehicle(True))
    var c1 = ghost(Vehicle(Car(passengers=passengers, four_doors=True)))
    var c2 = ghost(Vehicle(Car(passengers=passengers, four_doors=False)))
