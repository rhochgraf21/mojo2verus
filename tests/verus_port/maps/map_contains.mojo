# verus-test: maps.rs::map_contains
# verus-expect: ok
# `map![10int => 100int, 20int => 200int]` is the ghost dict literal `{10: 100, 20: 200}` (a spec Map);
# `contains_key(k)` is `k in m`; `contains_value(v)` is vstd's definition
# `exists|k| m.dom().contains(k) && m[k] == v`, i.e.
# `exists(Int, lambda k: trigger(k in m) and m[k] == v)`.
# `broadcast use group_map_extra` has no counterpart: in Verus its lemmas supply the `contains_value`
# witnesses (here the key whose value is asked for), which mojo2verus must find itself.
@proof
def test():
    var m = ghost({10: 100, 20: 200})
    prove(10 in m)
    prove(exists(Int, lambda k: trigger(k in m) and m[k] == 200))
