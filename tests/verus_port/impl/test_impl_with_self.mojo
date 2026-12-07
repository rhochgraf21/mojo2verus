# verus-test: impl.rs::test_impl_with_self
# verus-expect: ok
@fieldwise_init
struct Bike(Copyable, Equatable):
    var hard_tail: Bool

    @spec
    def id(self) -> Self:
        return self
