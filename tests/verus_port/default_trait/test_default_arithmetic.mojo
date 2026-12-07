# verus-test: default_trait.rs::test_default_arithmetic
# verus-expect: ok
def test():
    var x = UInt32()
    var y = x + 5
    prove(y == 5)
