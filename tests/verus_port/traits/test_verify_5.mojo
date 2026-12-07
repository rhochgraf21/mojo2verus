# verus-test: traits.rs::test_verify_5
# verus-expect: fail 1
trait T:
    @spec
    def req(self) -> Bool:
        ...

    @requires(self.req())
    def f(self):
        ...


@fieldwise_init
struct S(T):
    @spec
    def req(self) -> Bool:
        return True

    def f(self):
        pass


def test1(s: S):
    s.f()


def test2[A: T](a: A):
    a.f()  # FAILS
