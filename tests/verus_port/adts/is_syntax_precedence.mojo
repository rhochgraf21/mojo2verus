# verus-test: adts.rs::is_syntax_precedence
# verus-expect: ok
# `enum ThisOrThat { This(nat), That { v: int } }` -> `Variant[UInt, That]` (`nat` -> `UInt`, the named-field
# variant -> struct `That` with `v: Int`); `t is This` -> `t.isa[UInt]()`, `t !is This` -> `not t.isa[UInt]()`;
# `match` arms -> `isa` tests (Variant has no patterns).
from std.utils import Variant


@fieldwise_init
struct That(Copyable, Equatable):
    var v: Int


comptime ThisOrThat = Variant[UInt, That]


@proof
@requires(t.isa[UInt]())
def uses_is(t: ThisOrThat):
    prove(t.isa[UInt]() != t.isa[That]())
