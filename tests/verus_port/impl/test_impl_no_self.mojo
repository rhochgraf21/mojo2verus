# verus-test: impl.rs::test_impl_no_self
# verus-expect: ok
@fieldwise_init
struct Bike(Copyable, Equatable):
    var hard_tail: Bool

    @staticmethod
    @ensures(result.hard_tail)
    def new() -> Bike:
        return Bike(True)
