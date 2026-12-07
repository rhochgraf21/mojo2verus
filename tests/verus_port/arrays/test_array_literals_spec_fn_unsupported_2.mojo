# verus-test: arrays.rs::test_array_literals_spec_fn_unsupported_2
# verus-expect: ok
def test():
    var a = ghost([UInt64(3), 4, 5])
    prove(a[1] == 4)
