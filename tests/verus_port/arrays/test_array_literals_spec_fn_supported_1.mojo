# verus-test: arrays.rs::test_array_literals_spec_fn_supported_1
# verus-expect: ok
@spec
def test() -> Array[UInt64, 3]:
    return [3, 4, 5]
