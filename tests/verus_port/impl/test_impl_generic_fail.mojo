# verus-test: impl.rs::test_impl_generic_fail
# verus-expect: fail 1
@fieldwise_init
struct Wrapper[A: Copyable & Deinitable](Copyable):
    var v: Self.A

    @spec
    def take(self) -> Self.A:
        return self.v


@proof
def test_impl_1(a: int):
    var w = ghost(Wrapper[int](a))
    prove(w.take() != a)  # FAILS
