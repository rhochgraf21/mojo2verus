# verus-test: hash.rs::test_hash_map
# verus-expect: ok
# `HashMap<u32, i8>` is `Dict[UInt32, Int8]` (a vstd Map in specs); `m@ == Map::empty()` is
# `len(m) == 0`; `is_empty()` is `not m`; `insert(k, v)` (result unused) is `m[k] = v`;
# `contains_key` / `m@.contains_key` is `in`; `get` is `get` (an Optional); `remove(&k)`
# (result unused, no panic) is `pop(k, default)`; `clear()` is `clear()`.
from std.collections import Dict


def test():
    var m = Dict[UInt32, Int8]()
    prove(len(m) == 0)

    var b = not m
    prove(b)

    m[3] = 4

    b = not m
    prove(not b)

    m[6] = -8
    prove(m[3] == 4)

    b = UInt32(3) in m
    prove(b)

    var n = len(m)
    prove(n == 2)

    var v = m.get(6)
    if v:
        prove(v.value() == -8)
    else:
        prove(False)

    _ = m.pop(6, 0)
    prove(not (UInt32(6) in m))
    prove(UInt32(3) in m)

    m.clear()
    prove(not (UInt32(3) in m))
    b = UInt32(3) in m
    prove(not b)
