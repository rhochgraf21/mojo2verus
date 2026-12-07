# verus-test: expand_errors.rs::test2_expand_error
# verus-expect: fail 1
# `--expand-errors` notes are not compared. `enum Message { Quit(bool), Move { x: i32, y: i32 }, Write(bool) }`
# -> `Variant[Quit, Move, Write]` (one struct per variant, since Quit and Write share the payload type).
from std.utils import Variant


@fieldwise_init
struct Quit(Copyable):
    var b: Bool


@fieldwise_init
struct Move(Copyable):
    var x: Int32
    var y: Int32


@fieldwise_init
struct Write(Copyable):
    var b: Bool


comptime Message = Variant[Quit, Move, Write]


@spec
def is_good_integer_2(x: int) -> Bool:
    return x >= 0 and x != 5


@spec
def is_good_message_2(msg: Message) -> Bool:
    if msg.isa[Quit]():
        return msg[Quit].b
    elif msg.isa[Move]():
        return is_good_integer_2(msg[Move].x - msg[Move].y)
    else:
        return msg[Write].b


@spec
def is_good(msg: Message) -> Bool:
    return is_good_message_2(msg)


@proof
def test_expansion_multiple_call():
    var x = Message(Move(x=5, y=6))
    prove(is_good(x))  # FAILS
