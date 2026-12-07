# verus-test: traits_extend_ensures.rs::test_basic_generic
# verus-expect: ok
trait Tr:
    @staticmethod
    def stuff[T: Copyable](x: T) -> T:
        ...


@fieldwise_init
struct X(Tr):
    @staticmethod
    @ensures(result == x)
    def stuff[T: Copyable](x: T) -> T:
        return x.copy()


def test():
    var r = X.stuff(15)
    prove(r == 15)
