# verus-test: basic.rs::test_mut_self
# verus-expect: ok
# Rust `mut self` (by value) -> Mojo `var self`.
@fieldwise_init
struct T(Copyable, Movable):
    var i: UInt64

    @requires(self.i == 0)
    @ensures(result == self.i)
    def test(var self) -> UInt64:
        self.i = 20
        prove(self.i == 20)
        return 0

    @requires(self.i == 0)
    @ensures(self.i == 0 and result.i == 20)
    def test2(var self) -> Self:
        self.i = 20
        prove(self.i == 20)
        return self^
