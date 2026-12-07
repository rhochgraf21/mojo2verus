# verus-test: adts.rs::test_enum_unit
# verus-expect: ok
# `enum AB { A, B(nat) }` -> `Variant[A, UInt]` (unit variant as an empty struct; `nat` payload -> `UInt`).
from std.utils import Variant


@fieldwise_init
struct A(Copyable, Equatable):
    pass


comptime AB = Variant[A, UInt]


@spec
def is_a(l: AB) -> Bool:
    return l == AB(A())
