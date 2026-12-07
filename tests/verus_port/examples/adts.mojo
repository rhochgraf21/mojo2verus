# verus-test: examples/adts.rs
# verus-expect: ok
# Partial port: test_result is omitted (Mojo has no Result type); everything else is kept.
# Enums with payloads are Variants (`Car` and `Train(bool)` have distinct payload types);
# `v is Car` is `v.isa[Car[UInt64]]()`, `v matches Train(true)` is `isa[Bool]() and v[Bool]`.
from std.utils import Variant


@fieldwise_init
struct Car[P: Copyable & Deinitable](Copyable):
    var four_doors: Bool
    var passengers: Self.P


comptime Vehicle = Variant[Car[UInt64], Bool]


def test_struct_1(p: UInt64):
    var c1 = Car[UInt64](True, p)
    prove(c1.passengers == p)
    prove(Car[UInt64](four_doors=True, passengers=p).passengers == p)


def test_structural_eq(passengers: UInt64):
    var c1 = Car[UInt64](True, passengers)
    var c2 = Car[UInt64](False, passengers)
    var c3 = Car[UInt64](True, passengers)
    prove(c1 == c3)
    prove(c1 != c2)
    var t = Vehicle(True)
    var ca = Vehicle(c1.copy())
    prove(t != ca)


comptime Vehicle2 = Variant[Car[UInt64], Bool]


def test_is_variant_1(v: Vehicle2):
    if v.isa[Car[UInt64]]():
        prove(v.isa[Car[UInt64]]())
    else:
        prove(v.isa[Bool]())


@requires(v.isa[Bool]() and v[Bool] == True)
def test_is_variant_2(v: Vehicle2):
    pass


@ensures(result == (o.value() if o is not None else 0))
def test_option(o: Optional[UInt64]) -> UInt64:
    match o:
        case .Some(v):
            return v
        case _:
            return 0


def main():
    pass
