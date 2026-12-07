# verus-test: maps.rs::map_insert_implies_contains
# verus-expect: ok
# Mojo has no functional (non-mutating) Map insert, so `m: Map<int, int>` is an owned executable
# `var m: Dict[Int, Int]` argument (a Map in specs) and `m2 = m.insert(1, 2).insert(3, 4)` is
# `m[1] = 2; m[3] = 4` (the original `m` is not used afterwards). `contains_key` is `in`;
# `contains_value(v)` is vstd's definition `exists|k| m.dom().contains(k) && m[k] == v`, i.e.
# `exists(Int, lambda k: trigger(k in m) and m[k] == v)`.
# `broadcast use group_map_extra` has no counterpart: in Verus its lemmas supply the `contains_value`
# witnesses (here the key whose value is asked for), which mojo2verus must find itself.
from std.collections import Dict


def test(var m: Dict[Int, Int]):
    m[1] = 2
    m[3] = 4
    prove(1 in m)
    prove(exists(Int, lambda k: trigger(k in m) and m[k] == 4))
