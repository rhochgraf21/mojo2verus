# verus-test: default_trait.rs::test_default_vec_u32_ok
# verus-expect: ok
def test():
    var v: List[UInt32] = List[UInt32]()
    prove(len(v) == 0)
