# verus-test: traits.rs::test_default4
# verus-expect: reject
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
        return Self.g()
