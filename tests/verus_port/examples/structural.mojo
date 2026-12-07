# verus-test: examples/structural.rs
# verus-expect: ok
# derive(PartialEq) is an explicit field-wise __eq__ (Mojo needs it for `==` in executable code).
@fieldwise_init
struct Thing(Copyable):
    def __eq__(self, other: Self) -> Bool:
        return True


@fieldwise_init
struct Car(Copyable):
    var passengers: UInt64
    var four_doors: Bool

    def __eq__(self, other: Self) -> Bool:
        return self.passengers == other.passengers and self.four_doors == other.four_doors


@fieldwise_init
struct CarThing(Copyable):
    var passengers: Thing
    var four_doors: Bool


def one():
    var c1 = CarThing(Thing(), True)
    var c2 = CarThing(Thing(), True)
    prove(c1 == c2)


def two(c1: Car, c2: Car):
    if c1 == c2:
        prove(c1 == c2)


def main():
    pass
