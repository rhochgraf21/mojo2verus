# verus-test: adts.rs::test_is_variant_get_named_field
# verus-expect: ok
# `enum Res<T> { Ok { t: T }, Err { v: u64 } }` (only used at `T = bool`) -> `Variant[ResOk[Bool], ResErr]`
# (one struct per named-field variant); `match` arms -> `isa` tests (Variant has no patterns).
from std.utils import Variant


@fieldwise_init
struct ResOk[T: Copyable & Deinitable](Copyable):
    var t: Self.T


@fieldwise_init
struct ResErr(Copyable):
    var v: UInt64


comptime Res = Variant[ResOk[Bool], ResErr]


@requires(m.isa[ResErr]())
@requires(m[ResErr].v == 42)
def test1(m: Res):
    if m.isa[ResOk[Bool]]():
        prove(False)
    elif m.isa[ResErr]():
        var v = m[ResErr].v
        prove(v == 42)


@ensures(iff(result, m.isa[ResOk[Bool]]() and m[ResOk[Bool]].t))
def test2(m: Res) -> Bool:
    if m.isa[ResOk[Bool]]() and m[ResOk[Bool]].t:
        return True
    return False


def caller():
    var r = test2(Res(ResOk[Bool](False)))
    prove(not r)
