# verus-test: traits.rs::test_termination_4_ok
# verus-expect: ok
# `exec_allows_no_decreases_clause` has no effect on this recursion with `decreases n`.
trait T:
    def f(self, x: Self, n: UInt64):
        ...


@fieldwise_init
struct S(T, Copyable):
    @decreases(n)
    def f(self, x: Self, n: UInt64):
        if n > 0:
            self.f(x, n - 1)
            x.f(self, n - 1)
