# verus-test: default_trait.rs::test_default_hash_set_u32_ok
# verus-expect: ok
from std.collections import Set


def test():
    var s: Set[UInt32] = Set[UInt32]()
    prove(len(s) == 0)
