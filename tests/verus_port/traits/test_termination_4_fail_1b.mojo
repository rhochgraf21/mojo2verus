# verus-test: traits.rs::test_termination_4_fail_1b
# verus-expect: fail 1
trait T:
    def f(self, x: Self, n: UInt64):
        ...


@fieldwise_init
struct S(T, Copyable):
    @decreases(n)
    def f(self, x: Self, n: UInt64):
        self.f(x, n - 1)  # FAILS
