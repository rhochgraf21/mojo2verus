# verus-test: traits.rs::test_default1
# verus-expect: fail 1
trait T:
    @staticmethod
    @spec
    def f() -> int:
        return 3


@fieldwise_init
struct S1(T):
    pass


@fieldwise_init
struct S2(T):
    @staticmethod
    @spec
    def f() -> int:
        return 4


@proof
def test():
    prove(S1.f() == 3)
    prove(S2.f() == 4)
    prove(S2.f() == 3)  # FAILS
