# verus-test: match.rs::test2_unreached
# verus-expect: ok
# `enum Hand { Left, Right }` -> a struct with a tag (`@wf`: 0 = Left, 1 = Right); matching the enum
# is matching the tag. `vstd::pervasive::unreached()` (requires false) -> `abort()`.
from std.os import abort


@wf(self.tag == 0 or self.tag == 1)
@fieldwise_init
struct Hand(Copyable):
    var tag: Int

    comptime LEFT = 0
    comptime RIGHT = 1


@ensures(result == 10)
def test() -> UInt64:
    match Hand(Hand.LEFT).tag:
        case 0:
            return 10
        case _:
            abort()
