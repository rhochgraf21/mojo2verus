# verus-test: default_trait.rs::test_default_bool_wrong
# verus-expect: fail 1
def test():
    var x = Bool()
    prove(x == True)  # FAILS
