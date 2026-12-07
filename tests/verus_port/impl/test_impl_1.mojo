# verus-test: impl.rs::test_impl_1
# verus-expect: ok
# `closed spec fn` -> `@spec` method (Mojo has no visibility); `b: &Bike` -> an immutable argument.
@fieldwise_init
struct Bike(Copyable, Equatable):
    var hard_tail: Bool

    @spec
    def is_hard_tail(self) -> Bool:
        return self.hard_tail


@requires(b.is_hard_tail())
def test_impl_1(var b: Bike):
    prove(b.hard_tail)


@requires(b.is_hard_tail())
def test_impl_2(b: Bike):
    prove(b.hard_tail)
