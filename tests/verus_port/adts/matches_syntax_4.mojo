# verus-test: adts.rs::matches_syntax_4
# verus-expect: ok
# `tracked enum S { This(nat), That { v: int }, Other { v: int } }` -> `Variant[UInt, That, Other]`;
# `t matches S::That { v: a } ==> P(a)` -> `implies(t.isa[That](), P(t[That].v))`; `match` arms -> `isa` tests.
# The `match` expression in the assert -> a conditional expression.
from std.utils import Variant


@fieldwise_init
struct That(Copyable):
    var v: Int


@fieldwise_init
struct Other(Copyable):
    var v: Int


comptime S = Variant[UInt, That, Other]


@proof
@requires(t.isa[That]() and t[That].v > 3 and t[That].v < 5)
def test1(t: S):
    prove(t.isa[That]())
    prove(t[That].v == 4 if t.isa[That]() else False)
