# verus-test: traits.rs::test_termination_4_fail_1a
# verus-expect: fail 2
trait T:
    def f(self, x: Self, n: UInt64):
        ...


@fieldwise_init
struct S(T, Copyable):
    @decreases(0)
    def f(self, x: Self, n: UInt64):
        self.f(x, n - 1)  # FAILS (twice)
