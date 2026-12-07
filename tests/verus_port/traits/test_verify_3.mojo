# verus-test: traits.rs::test_verify_3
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
        return False

    def f(self):
        pass


def test():
    var s = S()
    s.f()  # FAILS
