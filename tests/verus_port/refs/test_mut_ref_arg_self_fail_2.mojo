# verus-test: refs.rs::test_mut_ref_arg_self_fail_2
# verus-expect: fail 2
# `let Value { v } = *self; *self = Value { v: v + 1 }` -> `var v = self.v; self = Value(v + 1)`.
@fieldwise_init
struct Value(Copyable, Movable):
    var v: UInt64

    @requires(self.v < 10)
    @ensures(self.v == old(self).v + 1)
    def add1(mut self):
        var v = self.v
        self = Value(v + 1)


def caller1():
    var v = Value(2)
    v.add1()
    prove(v.v == 4)  # FAILS


def caller2():
    var v = Value(12)
    v.add1()  # FAILS
