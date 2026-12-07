# verus-test: traits.rs::test_multiple
# verus-expect: fail 1
trait T1:
    @requires(u > 10)
    def f1(self, u: UInt64):
        ...


trait T2:
    @requires(u > 20)
    def f2(self, u: UInt64):
        ...


@fieldwise_init
struct S(T1, T2):
    def f1(self, u: UInt64):
        pass

    def f2(self, u: UInt64):
        pass


def test[A: T1 & T2](a: A):
    a.f1(25)
    a.f2(25)
    a.f1(15)
    a.f2(15)  # FAILS
