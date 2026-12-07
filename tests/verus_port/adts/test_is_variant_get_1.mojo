# verus-test: adts.rs::test_is_variant_get_1
# verus-expect: ok
# `#[is_variant] enum Maybe<T> { Some(T), None }` -> `Optional[T]`; `is_Some()` -> `is not None`,
# `get_Some_0()` -> `.value()`.
@requires(m is not None and m.value() > 10)
def test1(m: Optional[UInt64]):
    pass
