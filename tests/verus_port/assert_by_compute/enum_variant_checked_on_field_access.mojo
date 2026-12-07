# verus-test: assert_by_compute.rs::enum_variant_checked_on_field_access
# verus-expect: reject
# `assert(e) by (compute)` / `by (compute_only)` -> `prove(e, by=compute)` / `prove(e, by=compute_only)` (no DSL
# counterpart yet; the obvious extension).
# `enum E { A(int), B(u8) }` -> `Variant[Int, UInt8]`; `e->B_0` -> `e[UInt8]`.
from std.utils import Variant

comptime E = Variant[Int, UInt8]


@proof
@ensures(x <= 255)
def in_range(x: UInt8):
    pass


@proof
@ensures(False)
def test():
    prove(E(Int(300))[UInt8] == 300, by=compute_only)  # FAILS
