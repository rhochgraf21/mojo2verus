# verus-test: expand_errors.rs::test3_expand_requires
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
def is_good_integer_3(x: int) -> Bool:
    return x >= 0 and x != 5


@spec
def is_good_message_3(msg: Message) -> Bool:
    if msg.isa[Quit]():
        return msg[Quit].b
    elif msg.isa[Move]():
        return is_good_integer_3(msg[Move].x - msg[Move].y)
    else:
        return msg[Write].b


@proof
@requires(b)
@requires(is_good_message_3(m))
@ensures(is_good_integer_3(result))
def test_require_failure(m: Message, b: Bool) -> int:
    return 0


@proof
def test_3(x: int):
    var x2 = Message(Move(x=0, y=5))
    use_lemma(test_require_failure(x2, True))  # FAILS
