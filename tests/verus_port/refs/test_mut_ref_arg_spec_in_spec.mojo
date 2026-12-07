# verus-test: refs.rs::test_mut_ref_arg_spec_in_spec
# verus-expect: reject
@spec
def add1(mut a: UInt64):
    a = a + 1
