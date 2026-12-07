# verus-test: match.rs::test_if_let2
# verus-expect: ok
# `enum E { X(u64) }` -> `Variant[UInt64]`; `if let E::X(u) = e` -> `if e.isa[UInt64]()` with `u = e[UInt64]`.
from std.utils import Variant

comptime E = Variant[UInt64]


@proof
def test_ep(e: E):
    if e.isa[UInt64]():
        prove(e[UInt64] >= 0)
    else:
        prove(False)


def test_ee(e: E):
    if e.isa[UInt64]():
        var u = e[UInt64]
        prove(u >= 0)
    else:
        prove(False)
