# verus-test: traits.rs::trait_argument_names_issue278_2
# verus-expect: ok
# The impl's renamed return binder `(result: usize)` is Mojo's `result` already.
trait T:
    @ensures(result == a)
    def f(self, a: UInt) -> UInt:
        ...


@fieldwise_init
struct S(T):
    def f(self, b: UInt) -> UInt:
        return b
