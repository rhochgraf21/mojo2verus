# verus-test: adts.rs::get_syntax_1
# verus-expect: ok
# `enum ThisOrThat { This(nat), That { v: int } }` -> `Variant[UInt, That]` (`nat` -> `UInt`, the named-field
# variant -> struct `That` with `v: Int`); `t is This` -> `t.isa[UInt]()`, `t !is This` -> `not t.isa[UInt]()`;
# `match` arms -> `isa` tests (Variant has no patterns).
# `t->v` -> `t[That].v`.
from std.utils import Variant


@fieldwise_init
struct That(Copyable, Equatable):
    var v: Int


comptime ThisOrThat = Variant[UInt, That]


@proof
@requires(t.isa[That]() and t[That].v == 3)
def test1(t: ThisOrThat):
    if t.isa[UInt]():
        pass
    elif t.isa[That]():
        prove(t[That].v == 3)
