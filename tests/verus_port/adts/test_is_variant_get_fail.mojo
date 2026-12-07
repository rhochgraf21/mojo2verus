# verus-test: adts.rs::test_is_variant_get_fail
# verus-expect: fail 1
# `#[is_variant] enum Maybe<T> { Some(T), None }` -> `Optional[T]`; `is_Some()` -> `is not None`,
# `get_Some_0()` -> `.value()`.
# `m->0` (an unchecked spec projection) -> `m.value()` in specs; `unreached()` -> `abort()`.
from std.os import abort


@requires(m.value() == 4)
def test1(m: Optional[UInt64]) -> UInt64:
    if m:
        var v = m.value()
        return v
    else:
        abort()  # FAILS


def test2():
    var m = Optional[UInt64](None)
    assume(m.value() == 4)
    _ = test1(m)
