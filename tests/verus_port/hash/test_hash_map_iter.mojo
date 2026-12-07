# verus-test: hash.rs::test_hash_map_iter
# verus-expect: ok
# `for (k, v) in m.iter()` is `for e in m.items()` (`e.key`, `e.value`). The loop invariant on
# `iter.seq()` has no counterpart (iteration order is not exposed to Mojo specs); mojo2verus's Dict
# model relates each visited entry to the map directly. `m@.contains_pair(k, v)` is
# `k in m and m[k] == v`; `m@.kv_pairs().contains((k, v))` is the same.
from std.collections import Dict


def test_iter():
    var m = Dict[UInt32, Int8]()
    prove(len(m) == 0)

    m[3] = 4
    m[6] = -8
    prove(UInt32(3) in m and m[3] == 4)
    prove(UInt32(6) in m and m[6] == -8)

    for e in m.items():
        prove(e.key in m and m[e.key] == e.value)
        prove(implies(e.key == 3, e.value == 4))
        prove(implies(e.key == 6, e.value == -8))
