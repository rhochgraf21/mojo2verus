# verus-test: examples/impl_basic.rs
# verus-expect: ok
@fieldwise_init
struct Car(Copyable):
    var four_doors: Bool
    var passengers: UInt64

    @staticmethod
    @ensures(result.passengers == 201)
    def new() -> Car:
        return Car(False, 201)

    @ensures(result == self.passengers)
    def get_passengers(self) -> UInt64:
        return self.passengers


@fieldwise_init
struct TemplateCar[V: Copyable & Deinitable](Copyable):
    var four_doors: Bool
    var passengers: UInt64
    var the_v: Self.V

    @staticmethod
    @ensures(result.passengers == 205 and result.the_v == v)
    def template_new(v: Self.V) -> Self:
        return Self(False, 205, v.copy())

    @ensures(result == self.passengers)
    def template_get_passengers(self) -> UInt64:
        return self.passengers

    @ensures(result == self.the_v)
    def template_get_v(self) -> Self.V:
        return self.the_v.copy()


def main():
    var c = Car(True, 3)
    var p = c.get_passengers()
    prove(p < 4)
    var c2 = Car.new()
    var p2 = c2.get_passengers()
    prove(p2 == 201)
    var c3 = TemplateCar[UInt64].template_new(5)
    var p3 = c3.template_get_passengers()
    prove(p3 == 205)
    var v = c3.template_get_v()
    prove(v == 5)
