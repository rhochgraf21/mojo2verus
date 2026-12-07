# verus-test: traits.rs::const_trait_ensures_fail
# verus-expect: fail 1
# Rust `const trait`/`const impl` have no Mojo counterpart; the trait and impls are ordinary ones.
trait T:
    @staticmethod
    @ensures(result == 3)  # TRAIT
    def f() -> UInt8:
        ...


@fieldwise_init
struct B(T):
    @staticmethod
    def f() -> UInt8:
        return 3


@fieldwise_init
struct Unit(T):
    @staticmethod
    def f() -> UInt8:
        return 4  # FAILS


def test():
    var c1 = B.f()
    var c2 = Unit.f()
    prove(c1 == 3)
    prove(c2 == 3)
