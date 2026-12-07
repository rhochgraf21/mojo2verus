# verus-test: adts.rs::test_struct_1
# verus-expect: fail 1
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


def test_struct_1(p: Int):
    prove(Car(four_doors=True, passengers=p).passengers == p)
    prove(Car(passengers=p, four_doors=True).passengers == p)  # fields intentionally out of order
    prove(Car(four_doors=True, passengers=p).passengers != p)  # FAILS
