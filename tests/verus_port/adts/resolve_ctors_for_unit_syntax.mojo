# verus-test: adts.rs::resolve_ctors_for_unit_syntax
# verus-expect: fail 1
# Unit struct `Animal` -> an empty struct; `let Self = y` -> a one-case `match`;
# `enum Direction { Left, Right }` -> `Variant[Left, Right]` of empty structs (matched with `isa`).
from std.utils import Variant


@fieldwise_init
struct Animal(Copyable):
    @staticmethod
    def new():
        var y = Self()
        match y:
            case Self():
                prove(False)  # FAILS


comptime Ani = Animal


def mk_animal():
    pass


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
        pass


def direction_new():
    var y = Direction(Left())
    if y.isa[Left]():
        pass
    elif y.isa[Right]():
        prove(False)
