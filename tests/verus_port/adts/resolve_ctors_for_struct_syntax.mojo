# verus-test: adts.rs::resolve_ctors_for_struct_syntax
# verus-expect: ok
# Irrefutable `let Ani { num_legs } = y` -> a one-case `match` with a struct pattern;
# `enum Direction { Left{}, Right{} }` -> `Variant[Left, Right]` of empty structs (matched with `isa`);
# `impl Direction { fn new() }` -> a free function (a Variant alias has no methods).
from std.utils import Variant


@fieldwise_init
struct Animal(Copyable):
    var num_legs: UInt8

    @staticmethod
    def new():
        var y = Self(num_legs=4)
        match y:
            case Self(num_legs=num_legs):
                prove(num_legs == 4)


comptime Ani = Animal


def mk_animal():
    var y = Ani(num_legs=3)
    match y:
        case Ani(num_legs=num_legs):
            prove(num_legs == 3)


@fieldwise_init
struct Left(Copyable):
    pass


@fieldwise_init
struct Right(Copyable):
    pass


comptime Direction = Variant[Left, Right]
comptime Node = Direction


def mk_node():
    var y = Node(Left())
    if y.isa[Left]():
        pass
    elif y.isa[Right]():
        prove(False)


def direction_new():
    var y = Direction(Left())
    if y.isa[Left]():
        pass
    elif y.isa[Right]():
        prove(False)
