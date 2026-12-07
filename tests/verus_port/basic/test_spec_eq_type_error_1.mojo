# verus-test: basic.rs::test_spec_eq_type_error_1
# verus-expect: reject
@requires(a == b)
def test(a: UInt64, b: Optional[UInt64]):
    pass
