# verus-test: match.rs::test_if_let2_fails2
# verus-expect: fail 1
# `enum E { X(u64), Y(bool) }` -> `Variant[UInt64, Bool]`; `if let E::X(u) = e` -> `if e.isa[UInt64]()`
# with `u = e[UInt64]`; `e: &E` -> an immutable argument.
from std.utils import Variant

comptime E = Variant[UInt64, Bool]


def test_ee(e: E):
    if e.isa[UInt64]():
        var u = e[UInt64]
        prove(u >= 0)
    else:
        prove(False)  # FAILS
