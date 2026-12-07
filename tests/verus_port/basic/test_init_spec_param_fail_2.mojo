# verus-test: basic.rs::test_init_spec_param_fail_2
# verus-expect: reject
@spec
def test1(x: UInt64):
    x = 5
