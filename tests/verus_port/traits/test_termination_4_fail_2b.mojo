# verus-test: traits.rs::test_termination_4_fail_2b
# verus-expect: fail 1
trait T:
    def f(self, x: Self, n: UInt64):
        ...


@fieldwise_init
struct S(T, Copyable):
    @decreases(n)
    def f(self, x: Self, n: UInt64):
        x.f(self, n - 1)  # FAILS
