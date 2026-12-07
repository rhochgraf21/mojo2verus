# verus-test: refs.rs::test_mut_ref_arg_self_complex_pass
# verus-expect: ok
# `let Value { v } = *self; *self = Value { v: v + 1 }` -> `var v = self.v; self = Value(v + 1)`.
@fieldwise_init
struct Value(Copyable, Movable):
    var v: UInt64

    @requires(self.v < 10)
    @ensures(self.v == old(self).v + 1)
    def add1(mut self):
        var v = self.v
        self = Value(v + 1)


@fieldwise_init
struct Wrap(Copyable, Movable):
    var w: Value

    @requires(self.w.v == 2)
    def outer(mut self):
        self.w.add1()
        prove(self.w.v == 3)
