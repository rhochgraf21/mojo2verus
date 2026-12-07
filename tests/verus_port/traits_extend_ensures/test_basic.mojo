# verus-test: traits_extend_ensures.rs::test_basic
# verus-expect: fail 2
# The trait's named tuple pattern `(a, _)` is `result[0]`; the impl's `(a, b)` is `result`.
trait Tr:
    @staticmethod
    @ensures(0 <= result[0] and result[0] < 20)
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
    prove(0 <= r[0] and r[0] < 20)
    prove(25 <= r[1] and r[1] < 40)
    prove(False)  # FAILS


def test2():
    var r = X.stuff()
    prove(0 <= r[0] and r[0] < 20)
    prove(25 <= r[1] and r[1] < 40)
