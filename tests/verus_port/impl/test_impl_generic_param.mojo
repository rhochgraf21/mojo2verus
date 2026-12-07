# verus-test: impl.rs::test_impl_generic_param
# verus-expect: ok
@fieldwise_init
struct Two[A: Copyable & Deinitable, B: Copyable & Deinitable](Copyable):
    var a: Self.A
    var b: Self.B


@fieldwise_init
struct Wrapper[A: Copyable & Deinitable](Copyable):
    var v: Self.A

    @spec
    def take[B: Copyable & Deinitable](self, b: B) -> Two[Self.A, B]:
        return Two[Self.A, B](self.v, b)


@proof
def test_impl_1(a: int):
    var w = ghost(Wrapper[int](a))
    prove(w.take[Int32](Int32(12)) == Two[int, Int32](a, Int32(12)))
