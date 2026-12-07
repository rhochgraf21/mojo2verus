# verus-test: traits_extend_ensures.rs::test_renaming
# verus-expect: fail 4
# The implementations rename (flip) the parameters: the trait's `x` is the impl's `y` and vice versa.
trait Tr:
    @staticmethod
    @requires(x + 2 * y <= 200)
    @ensures(result <= 220)
    def stuff(x: UInt8, y: UInt8) -> UInt8:
        ...


@fieldwise_init
struct X(Tr):
    @staticmethod
    @ensures(result == y + 2 * x)
    def stuff(y: UInt8, x: UInt8) -> UInt8:
        return y + 2 * x


def test():
    var r = X.stuff(20, 30)
    prove(r == 80)
    prove(False)  # FAILS


@fieldwise_init
struct Y(Tr):
    @staticmethod
    @ensures(200 <= result and result <= 240)
    @ensures(y + 2 * x <= 200)
    def stuff(y: UInt8, x: UInt8) -> UInt8:
        return 100  # FAILS


def test2():
    var r = Y.stuff(20, 30)
    prove(200 <= r and r <= 220)
    prove(False)  # FAILS


@fieldwise_init
struct Z(Tr):
    @staticmethod
    @ensures(x + 2 * y <= 200)
    def stuff(y: UInt8, x: UInt8) -> UInt8:
        return 100  # FAILS


def test3():
    var r = Z.stuff(100, 50)
    prove(False)
