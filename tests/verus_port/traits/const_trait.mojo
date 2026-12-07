# verus-test: traits.rs::const_trait
# verus-expect: ok
# Rust `const trait`/`const impl` have no Mojo counterpart; the trait and impls are ordinary ones.
# `impl T for bool` / `for ()`: structs B and U stand for bool and ().
trait T:
    @staticmethod
    def f() -> UInt8:
        ...


trait U:
    pass


@fieldwise_init
struct B(T):
    @staticmethod
    @ensures(result == 3)
    def f() -> UInt8:
        return 3


@fieldwise_init
struct Unit(T, U):
    @staticmethod
    @ensures(result == 4)
    def f() -> UInt8:
        return 4


def test():
    var c1 = B.f()
    var c2 = Unit.f()
    prove(c1 == 3)
    prove(c2 == 4)
