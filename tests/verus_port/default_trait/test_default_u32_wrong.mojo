# verus-test: default_trait.rs::test_default_u32_wrong
# verus-expect: fail 1
def test():
    var x = UInt32()
    prove(x == 1)  # FAILS
