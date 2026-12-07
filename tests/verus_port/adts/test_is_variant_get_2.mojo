# verus-test: adts.rs::test_is_variant_get_2
# verus-expect: ok
# `#[is_variant] enum Maybe<T> { Some(T), None }` -> `Optional[T]`; `is_Some()` -> `is not None`,
# `get_Some_0()` -> `.value()`.
# `if let Maybe::Some(a) = v` -> `if v:` with `a = v.value()`; `unreached()` -> `abort()`.
from std.os import abort


@ensures(implies(m is not None, result == (m.value() == 3)))
@ensures(implies(m is None, not result))
def test1(m: Optional[UInt64]) -> Bool:
    match m:
        case .Some(v):
            return v == 3
        case .None:
            return False


def test2():
    var m = Optional[UInt64](UInt64(3))
    var res = test1(m)
    prove(res)


@requires(v is not None and v.value() == 5)
def test3(v: Optional[UInt64]):
    if v:
        var a = v.value()
        prove(a == 5)
    else:
        abort()
