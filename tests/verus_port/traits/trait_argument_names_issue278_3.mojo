# verus-test: traits.rs::trait_argument_names_issue278_3
# verus-expect: fail 1
trait T:
    @ensures(result == a)  # FAILS
    def f(self, a: UInt) -> UInt:
        ...


@fieldwise_init
struct S(T):
    def f(self, b: UInt) -> UInt:
        return 0
