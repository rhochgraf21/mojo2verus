# verus-test: expand_errors.rs::test8_ensures_reveal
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
@opaque
def is_good_integer_13(x: int) -> Bool:
    return x >= 0 and x != 5


@spec
@opaque
def is_good_message_13(msg: Message) -> Bool:
    if msg.isa[Quit]():
        return msg[Quit].b
    elif msg.isa[Move]():
        return is_good_integer_13(msg[Move].x - msg[Move].y)
    else:
        return msg[Write].b


@proof
@ensures(is_good_message_13(result))  # FAILS
def test_reveal_at_ensures(b: Bool) -> Message:
    var good_msg = Message(Move(x=0, y=0))
    reveal(is_good_message_13)
    return good_msg
