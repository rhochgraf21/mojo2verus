# verus-test: traits.rs::test_default18
# verus-expect: ok
# `impl T for bool`: Mojo cannot add conformances to Bool; a struct B stands for bool.
@fieldwise_init
struct S(Movable):
    pass


trait T:
    @staticmethod
    def f(var s: S) -> S:
        return s^


@fieldwise_init
struct B(T):
    pass


def test(var s: S) -> S:
    return B.f(s^)
