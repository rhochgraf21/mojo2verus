# verus-test: adts.rs::isnot_syntax_valid_fail
# verus-expect: fail 1
# `enum ThisOrThat { This(nat), That { v: int } }` -> `Variant[UInt, That]` (`nat` -> `UInt`, the named-field
# variant -> struct `That` with `v: Int`); `t is This` -> `t.isa[UInt]()`, `t !is This` -> `not t.isa[UInt]()`;
# `match` arms -> `isa` tests (Variant has no patterns).
from std.utils import Variant


@fieldwise_init
struct That(Copyable, Equatable):
    var v: Int


comptime ThisOrThat = Variant[UInt, That]


@proof
def uses_isnot(t: ThisOrThat):
    if t.isa[UInt]():
        prove(not t.isa[UInt]())  # FAILS
    elif t.isa[That]():
        prove(not t.isa[UInt]())
