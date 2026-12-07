# verus-test: traits.rs::test_verify_4
# verus-expect: fail 1
trait T:
    @spec
    def ens(self) -> Bool:
        ...

    @ensures(self.ens())  # TRAIT
    def f(self):
        ...


@fieldwise_init
struct S(T):
    @spec
    def ens(self) -> Bool:
        return False

    def f(self):  # FAILS
        pass
