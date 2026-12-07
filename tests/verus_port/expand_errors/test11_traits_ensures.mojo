# verus-test: expand_errors.rs::test11_traits_ensures
# verus-expect: fail 1
# `--expand-errors` notes are not compared. `impl T for u64` -> struct `U64`.
trait T:
    @staticmethod
    @spec
    def f() -> Bool:
        ...

    @staticmethod
    @proof
    @ensures(Self.f())  # FAILS
    def test():
        ...


@fieldwise_init
struct U64(T):
    var v: UInt64

    @staticmethod
    @spec
    def f() -> Bool:
        return False

    @staticmethod
    @proof
    def test():
        pass
