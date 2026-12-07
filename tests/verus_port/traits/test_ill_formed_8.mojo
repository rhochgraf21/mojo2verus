# verus-test: traits.rs::test_ill_formed_8
# verus-expect: reject
# Verus rejects `requires` on a trait method implementation.
trait T1:
    def f(self):
        ...


@fieldwise_init
struct S(T1):
    @requires(True)
    def f(self):
        pass
