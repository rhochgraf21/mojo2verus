# verus-test: adts.rs::test_arrow_with_variant
# verus-expect: ok
# `enum E<T> { One { t: T }, Two { t: T }, Three(T) }` at `T = u64` -> `Variant[One[UInt64], Two[UInt64], UInt64]`;
# `e->One_t` -> `e[One[UInt64]].t`; `match` arms -> `isa` tests.
from std.utils import Variant


@fieldwise_init
struct One[T: Copyable & Deinitable](Copyable):
    var t: Self.T


@fieldwise_init
struct Two[T: Copyable & Deinitable](Copyable):
    var t: Self.T


comptime E = Variant[One[UInt64], Two[UInt64], UInt64]


@ensures(implies(e.isa[One[UInt64]](), result == (e[One[UInt64]].t == 3)))
@ensures(implies(e.isa[Two[UInt64]](), not result))
@ensures(implies(e.isa[UInt64](), result == (e[UInt64] == 4)))
def test1(e: E) -> Bool:
    if e.isa[One[UInt64]]():
        return e[One[UInt64]].t == 3
    elif e.isa[Two[UInt64]]():
        return False
    else:
        return e[UInt64] == 4
