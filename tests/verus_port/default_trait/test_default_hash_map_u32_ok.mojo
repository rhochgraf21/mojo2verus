# verus-test: default_trait.rs::test_default_hash_map_u32_ok
# verus-expect: ok
def test():
    var m: Dict[UInt32, UInt32] = Dict[UInt32, UInt32]()
    prove(len(m) == 0)
