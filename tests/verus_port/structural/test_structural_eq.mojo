# verus-test: structural.rs::test_structural_eq
# verus-expect: fail 1
# Rust `enum Vehicle { Car(Car), Train(bool) }` has distinct payload types: `Variant[Car, Bool]`.
from std.utils import Variant


@fieldwise_init
struct Car(Copyable):
    var four_doors: Bool
    var passengers: UInt64


comptime Vehicle = Variant[Car, Bool]


def test_structural_eq(passengers: UInt64):
    var c1 = Car(True, passengers)
    var c2 = Car(False, passengers)
    var c3 = Car(True, passengers)

    prove(c1 == c3)
    prove(c1 != c2)

    var t = Vehicle(True)
    var ca = Vehicle(c1.copy())

    prove(t != ca)
    prove(t == ca)  # FAILS
