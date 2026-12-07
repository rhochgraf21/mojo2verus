# verus-test: traits.rs::test_default3
# verus-expect: ok
trait T:
    @staticmethod
    @spec
    def f() -> int:
        ...

    @staticmethod
    @spec
    def g() -> int:
        return Self.f()


@fieldwise_init
struct S(T):
    @staticmethod
    @spec
    def f() -> int:
        return 3


@proof
def test():
    prove(S.g() == 3)
