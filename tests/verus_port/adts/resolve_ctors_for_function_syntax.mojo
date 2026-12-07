# verus-test: adts.rs::resolve_ctors_for_function_syntax
# verus-expect: ok
# Tuple struct `Animal(u8)` -> a struct with field `f0`; `enum Direction { Left(u8), Right(u8) }` repeats
# its payload type, so each variant is a one-field struct inside `Variant[Left, Right]` (matched with `isa`);
# `impl Direction { fn new() }` -> a free function.
from std.utils import Variant


@fieldwise_init
struct Animal(Copyable):
    var f0: UInt8

    @staticmethod
    def new():
        var y = Self(4)
        match y:
            case Self(f0=num_legs):
                prove(num_legs == 4)


comptime Ani = Animal


def mk_animal():
    pass


@fieldwise_init
struct Left(Copyable):
    var f0: UInt8


@fieldwise_init
struct Right(Copyable):
    var f0: UInt8


comptime Direction = Variant[Left, Right]
comptime Node = Direction


def mk_node():
    var y = Node(Left(12))
    if y.isa[Left]():
        var z = y[Left].f0
        prove(z == 12)
    elif y.isa[Right]():
        var z = y[Right].f0
        prove(False)


def direction_new():
    var y = Direction(Left(5))
    if y.isa[Left]():
        var z = y[Left].f0
        prove(z == 5)
    elif y.isa[Right]():
        var z = y[Right].f0
        prove(False)
