# verus-test: maps.rs::test_map_from_set
# verus-expect: ok
# `Set::empty().insert(1).insert(2).insert(3)` is the ghost set literal `{1, 2, 3}`;
# `Map::new(s, |k| e)` is the dict comprehension `{k: e for k in s}`; `m[k]` is `m[k]`.
@proof
def test_map_new():
    var s1 = ghost({1, 2, 3})
    var m1 = ghost({k: 10 * k for k in s1})
    prove(m1[2] == 20)
