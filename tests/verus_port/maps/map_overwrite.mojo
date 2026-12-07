# verus-test: maps.rs::map_overwrite
# verus-expect: ok
# Mojo has no functional (non-mutating) Map insert, so the spec-map chain
# `map![1 => 1, 2 => 3].insert(1, 2).insert(2, 4)` is an executable `Dict[Int, Int]` built from the dict
# literal `{1: 1, 2: 3}` followed by `m[1] = 2` and `m[2] = 4` (specs see the Map); `m.insert(1, 3)` is
# `m[1] = 3` (the original `m` is not used after it; Verus binds it to `m2` and repeats `m.insert(1, 3)`
# in each assert: the same value). `contains_value(v)` is vstd's definition
# `exists|k| m.dom().contains(k) && m[k] == v`, i.e. `exists(Int, lambda k: trigger(k in m) and m[k] == v)`;
# `int` values are `Int` (all values are small).
# `broadcast use group_map_extra` has no counterpart: in Verus its lemmas supply the `contains_value`
# witnesses (here the key whose value is asked for), which mojo2verus must find itself.
from std.collections import Dict


def test():
    var m: Dict[Int, Int] = {1: 1, 2: 3}
    m[1] = 2
    m[2] = 4

    # inclusions
    prove(exists(Int, lambda k: trigger(k in m) and m[k] == 2))
    prove(exists(Int, lambda k: trigger(k in m) and m[k] == 4))

    # non-inclusions
    prove(not exists(Int, lambda k: trigger(k in m) and m[k] == 1))
    prove(not exists(Int, lambda k: trigger(k in m) and m[k] == 3))
    prove(not exists(Int, lambda k: trigger(k in m) and m[k] == 5))

    # overwrite one of the keys
    m[1] = 3
    prove(exists(Int, lambda k: trigger(k in m) and m[k] == 3))  # it has the new value
    prove(not exists(Int, lambda k: trigger(k in m) and m[k] == 2))  # it does not have the old value
    prove(exists(Int, lambda k: trigger(k in m) and m[k] == 4))  # it retains the unrelated value from the other key
