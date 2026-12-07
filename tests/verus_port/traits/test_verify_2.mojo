# verus-test: traits.rs::test_verify_2
# verus-expect: fail 1
trait T:
    @ensures(False)  # TRAIT
    def f(self):
        ...


@fieldwise_init
struct S(T):
    def f(self):  # FAILS
        pass
