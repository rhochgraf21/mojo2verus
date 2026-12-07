# verus-test: traits.rs::test_verify_1
# verus-expect: fail 1
trait T:
    @requires(False)
    def f(self):
        ...


@fieldwise_init
struct S(T):
    def f(self):
        pass


def test():
    var s = S()
    s.f()  # FAILS
