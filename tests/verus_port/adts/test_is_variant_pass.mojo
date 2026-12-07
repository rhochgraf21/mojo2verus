# verus-test: adts.rs::test_is_variant_pass
# verus-expect: ok
# `#[is_variant] enum Maybe<T> { Some(T), None }` -> `Optional[T]`; `is_Some()` -> `is not None`,
# `get_Some_0()` -> `.value()`.
def test1(m: Optional[UInt64]):
    match m:
        case .Some(_):
            prove(m is not None)
        case .None:
            prove(m is None)
