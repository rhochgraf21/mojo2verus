# verus-test: impl.rs::test_generic_struct
# verus-expect: ok
# `template_get_v(self)` consumes `self` in Rust; the port takes `var self` and moves the field out.
@fieldwise_init
struct TemplateCar[V: Copyable & Deinitable](Copyable):
    var four_doors: Bool
    var passengers: UInt64
    var the_v: Self.V

    @staticmethod
    @ensures(result.passengers == 205)
    @ensures(result.the_v == v)
    def template_new(var v: Self.V) -> TemplateCar[Self.V]:
        return TemplateCar[Self.V](False, 205, v^)

    @ensures(result == self.passengers)
    def template_get_passengers(self) -> UInt64:
        return self.passengers

    @ensures(result == self.the_v)
    def template_get_v(var self) -> Self.V:
        return self.the_v.copy()


def test1():
    var c3 = TemplateCar[UInt64].template_new(5)
    var p3 = c3.template_get_passengers()
    prove(p3 == 205)
    var v = c3^.template_get_v()
    prove(v == 5)
