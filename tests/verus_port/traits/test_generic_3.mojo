# verus-test: traits.rs::test_generic_3
# verus-expect: fail 2
# `struct S<A, B>(A, B)` with `impl T for S<bool, bool>`: a struct of two Bools.
trait T:
    @spec
    def apple(self, b: Bool) -> Bool:
        ...

    @requires(self.apple(True))
    @ensures(True)
    def banana(self):
        ...


@requires(a.apple(True))
def f1[A: T](a: A):
    a.banana()


@fieldwise_init
struct S(T):
    var a0: Bool
    var a1: Bool

    @spec
    def apple(self, b: Bool) -> Bool:
        return self.a0 and self.a1 and b

    def banana(self):
        pass


def test1():
    var s = S(True, True)
    s.banana()
    f1(s)


def test2():
    var s = S(True, False)
    s.banana()  # FAILS


def test3():
    var s = S(True, False)
    f1(s)  # FAILS
