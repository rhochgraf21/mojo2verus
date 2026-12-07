# verus-test: traits.rs::trait_argument_names_issue278_1
# verus-expect: ok
trait T:
    @ensures(result == a)
    def f(self, a: UInt) -> UInt:
        ...


@fieldwise_init
struct S(T):
    def f(self, b: UInt) -> UInt:
        return b
