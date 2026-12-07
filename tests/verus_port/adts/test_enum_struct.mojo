# verus-test: adts.rs::test_enum_struct
# verus-expect: ok
# `enum Thing { One { a: int }, Two(int) }` -> `Variant[One, Int]` with a struct `One` for the named-field
# variant (distinct payload types); `int` -> `Int` (exec).
from std.utils import Variant


@fieldwise_init
struct One(Copyable, Equatable):
    var a: Int


comptime Thing = Variant[One, Int]


def test(v: Int):
    var t = Thing(One(a=v))
