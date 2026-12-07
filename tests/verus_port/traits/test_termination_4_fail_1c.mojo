# verus-test: traits.rs::test_termination_4_fail_1c
# verus-expect: fail 2
# `exec_allows_no_decreases_clause`: g has no decreases clause, so it is `@partial`.
trait T:
    def f(self, x: Self, n: UInt64):
        ...


@fieldwise_init
struct S(T, Copyable):
    @decreases(n)
    def f(self, x: Self, n: UInt64):
        g(self, x, n - 1)  # FAILS (twice)


@partial
def g(x: S, y: S, n: UInt64):
    if n > 0:
        x.f(y, n - 1)
