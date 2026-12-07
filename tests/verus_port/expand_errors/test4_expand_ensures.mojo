# verus-test: expand_errors.rs::test4_expand_ensures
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
def is_good_integer_4(x: int) -> Bool:
    return x >= 0 and x != 5


@spec
def is_good_message_4(msg: Message) -> Bool:
    if msg.isa[Quit]():
        return msg[Quit].b
    elif msg.isa[Move]():
        return is_good_integer_4(msg[Move].x - msg[Move].y)
    else:
        return msg[Write].b


@proof
@ensures(is_good_message_4(result))  # FAILS
def test_ensures_failure(b: Bool) -> Message:
    var ret = Message(Write(True))
    if not b:
        ret = Message(Move(x=10, y=5))
    return ret
