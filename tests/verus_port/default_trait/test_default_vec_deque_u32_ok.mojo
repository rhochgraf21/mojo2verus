# verus-test: default_trait.rs::test_default_vec_deque_u32_ok
# verus-expect: ok
# `VecDeque<u32>` -> `Deque[UInt32]`.
from std.collections import Deque


def test():
    var v: Deque[UInt32] = Deque[UInt32]()
    prove(len(v) == 0)
