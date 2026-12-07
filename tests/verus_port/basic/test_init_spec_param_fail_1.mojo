# verus-test: basic.rs::test_init_spec_param_fail_1
# verus-expect: reject
@proof
def test1(x: UInt64):
    x = 5
