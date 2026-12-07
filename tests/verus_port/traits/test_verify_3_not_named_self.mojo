# verus-test: traits.rs::test_verify_3_not_named_self
# verus-expect: fail 1
# `fn f(not_named_self: &Self)` is a static method taking `Self`.
trait T:
    @staticmethod
    @spec
    def req(not_named_self: Self) -> Bool:
        ...

    @staticmethod
    @requires(Self.req(not_named_self))
    def f(not_named_self: Self):
        ...


@fieldwise_init
struct S(T):
    @staticmethod
    @spec
    def req(not_named_self: Self) -> Bool:
        return False

    @staticmethod
    def f(not_named_self: Self):
        pass


def test():
    var s = S()
    S.f(s)  # FAILS
