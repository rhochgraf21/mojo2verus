# verus-test: adts.rs::matches_syntax_1_pass
# verus-expect: ok
# `tracked enum S { This(nat), That { v: int }, Other { v: int } }` -> `Variant[UInt, That, Other]`;
# `t matches S::That { v: a } ==> P(a)` -> `implies(t.isa[That](), P(t[That].v))`; `match` arms -> `isa` tests.
from std.utils import Variant


@fieldwise_init
struct That(Copyable):
    var v: Int


@fieldwise_init
struct Other(Copyable):
    var v: Int


comptime S = Variant[UInt, That, Other]


@proof
@requires(implies(t.isa[That](), t[That].v == 3))
@requires(implies(t.isa[UInt](), t[UInt] == 4))
def test1(t: S):
    if t.isa[UInt]():
        prove(t[UInt] == 4)
    elif t.isa[That]():
        prove(t[That].v == 3)
