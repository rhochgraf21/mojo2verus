# verus-test: match.rs::test_if_let2_fails1
# verus-expect: fail 1
# `enum E { X(u64), Y(bool) }` -> `Variant[UInt64, Bool]`; `if let E::X(u) = e` -> `if e.isa[UInt64]()`
# with `u = e[UInt64]`; `e: &E` -> an immutable argument.
from std.utils import Variant

comptime E = Variant[UInt64, Bool]


@proof
def test_ep(e: E):
    if e.isa[UInt64]():
        prove(e[UInt64] >= 0)
    else:
        prove(False)  # FAILS
