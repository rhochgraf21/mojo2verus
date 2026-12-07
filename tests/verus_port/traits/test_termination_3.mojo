# verus-test: traits.rs::test_termination_3
# verus-expect: reject
trait T:
    @spec
    def f(self) -> Bool:
        ...


@fieldwise_init
struct S(T):
    @spec
    def f(self) -> Bool:
        return self.f()
