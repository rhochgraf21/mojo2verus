# verus-test: adts.rs::test_struct_4
# verus-expect: ok
# Rust `int` fields/params of the exec structs -> `Int` (Mojo structs cannot hold spec `int`s);
# the `mod M` with a private `Car` is omitted (Mojo has no inline modules).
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


def test_struct_4(passengers: Int):
    prove(Car(passengers=passengers, four_doors=True).passengers == passengers)
