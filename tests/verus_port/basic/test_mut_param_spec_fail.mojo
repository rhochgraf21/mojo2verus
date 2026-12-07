# verus-test: basic.rs::test_mut_param_spec_fail
# verus-expect: reject
# bodyless spec fn -> @trusted @spec.
@spec
@trusted
def f(var x: Int32) -> Int32:
    ...
