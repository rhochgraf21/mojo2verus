# verus-test: traits.rs::test_default2
# verus-expect: ok
trait T:
    @staticmethod
    @spec
    def f() -> int:
        ...

    @staticmethod
    @spec
    def g() -> int:
        return 3


@fieldwise_init
struct S(T):
    @staticmethod
    @spec
    def f() -> int:
        return Self.g()


@proof
def test():
    prove(S.f() == 3)
