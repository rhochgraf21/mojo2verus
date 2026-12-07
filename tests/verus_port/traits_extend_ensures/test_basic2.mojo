# verus-test: traits_extend_ensures.rs::test_basic2
# verus-expect: fail 2
trait Tr:
    @staticmethod
    def stuff() -> Tuple[UInt8, UInt8]:
        ...


@fieldwise_init
struct X(Tr):
    @staticmethod
    @ensures(25 <= result[1] and result[1] < 40)
    def stuff() -> Tuple[UInt8, UInt8]:
        return (10, 90)  # FAILS


def test():
    var r = X.stuff()
    prove(25 <= r[1] and r[1] < 40)
    prove(False)  # FAILS


def test2():
    var r = X.stuff()
    prove(25 <= r[1] and r[1] < 40)
