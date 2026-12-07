# verus-test: adts.rs::get_syntax_2_pass
# verus-expect: ok
# `tracked enum S<T> { This(T), That { v: int }, Other { t: T } }` at `T = nat` -> `Variant[UInt, That, Other[UInt]]`
# (`nat` -> `UInt`, one struct per named-field variant); `t->0` -> `t[UInt]`, `t->v` -> `t[That].v`.
from std.utils import Variant


@fieldwise_init
struct That(Copyable):
    var v: Int


@fieldwise_init
struct Other[T: Copyable & Deinitable](Copyable):
    var t: Self.T


comptime S = Variant[UInt, That, Other[UInt]]


@proof
@requires(implies(t.isa[That](), t[That].v == 3))
@requires(implies(t.isa[UInt](), t[UInt] == 2))
def test1(t: S):
    if t.isa[UInt]():
        prove(t[UInt] == 2)
    elif t.isa[That]():
        prove(t[That].v == 3)
