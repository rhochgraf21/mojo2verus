# verus-test: traits.rs::trait_fn_with_0_params
# verus-expect: fail 4
trait Tr:
    @staticmethod
    @spec
    def f() -> int:
        ...

    @staticmethod
    @ensures(result == Self.f())
    def exec_f() -> UInt64:
        ...


@fieldwise_init
struct X(Tr):
    @staticmethod
    @spec
    def f() -> int:
        return 5

    @staticmethod
    def exec_f() -> UInt64:
        return 5


@fieldwise_init
struct Y(Tr):
    @staticmethod
    @spec
    def f() -> int:
        return 6

    @staticmethod
    def exec_f() -> UInt64:
        return 6


@proof
def test():
    prove(X.f() == 5)
    prove(Y.f() == 6)


@proof
def test2():
    prove(X.f() == Y.f())  # FAILS


@proof
def test3[A: Tr, B: Tr]():
    prove(A.f() == B.f())  # FAILS


def test4():
    var x1 = X.exec_f()
    var x2 = X.exec_f()
    prove(x1 == x2)


def test5():
    var x1 = X.exec_f()
    var x2 = Y.exec_f()
    prove(x1 == x2)  # FAILS


def test6[A: Tr, B: Tr]():
    var x1 = A.exec_f()
    var x2 = B.exec_f()
    prove(x1 == x2)  # FAILS
