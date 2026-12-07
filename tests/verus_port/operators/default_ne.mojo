# verus-test: operators.rs::default_ne
# verus-expect: ok
# `!=` uses the default `ne` = `!eq` (Mojo: the Equatable trait's default `__ne__`).
@fieldwise_init
struct Foo(Copyable, Movable, Equatable):
    @ensures(result == False)
    def __eq__(self, other: Self) -> Bool:
        assume(False)
        return False


def test(paddr: Foo):
    var b = paddr != paddr
    prove(b == True)
