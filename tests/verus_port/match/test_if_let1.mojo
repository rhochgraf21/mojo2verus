# verus-test: match.rs::test_if_let1
# verus-expect: ok
# `enum E { X(u64), Y(bool) }` -> `Variant[UInt64, Bool]`; `if let E::X(u) = e` -> `if e.isa[UInt64]()`
# with `u = e[UInt64]`; `e: &E` -> an immutable argument.
from std.utils import Variant

comptime E = Variant[UInt64, Bool]


@proof
def test_ep(e: E):
    if e.isa[UInt64]():
        prove(e[UInt64] >= 0)


def test_ee(e: E):
    if e.isa[UInt64]():
        var u = e[UInt64]
        prove(u >= 0)
