# hash.rs

24 cases: 6 ported (1 verdicts match), 18 not portable.

| case | status | reason / notes | verdict match |
|---|---|---|---|
| test_default_hasher | not portable | `DefaultHasher` and its `Seq<Seq<u8>>` view (Mojo's Hasher has no spec model) | n/a |
| test_hash_map | ported | `HashMap<u32, i8>` -> `Dict[UInt32, Int8]`; `remove` -> `pop(k, default)`; gap (missing feature): `Dict.pop(k, default)` rejected ("Dict[UInt32, Int8].pop"); `Dict.clear()` also unsupported | no |
| test_hash_map_capacity_with_hasher | not portable | `capacity()`, `with_hasher(RandomState)`; Mojo Dict has no capacity or hasher-builder API | n/a |
| test_hash_set | ported | `HashSet<u32>` -> `Set[UInt32]`; `insert -> bool` -> `insert(x) is None`; `remove -> bool` -> `in` + `discard`; `get` -> `in`; gap (missing feature): `Set.insert` ("Set[UInt32].insert"), also `Set.discard`/`clear` unsupported | no |
| test_hash_set_with_hasher | not portable | `RandomState` hasher argument | n/a |
| test_hash_set_custom_hasher | not portable | custom `BuildHasher`, `builds_valid_hashers`, `with_capacity_and_hasher` | n/a |
| test_hash_map_box | not portable | `Box<u32>` keys | n/a |
| test_hash_set_box | not portable | `Box<u32>` keys | n/a |
| test_hash_map_struct | not portable | struct keys with an `external_body` `Hash` impl and `obeys_key_model` (Mojo Dict keys in mojo2verus are integers/Bool; Hash trait specs have no counterpart) | n/a |
| test_hash_set_struct | not portable | struct keys, `obeys_key_model` | n/a |
| test_hash_map_struct_fails | not portable | fails only for lack of `obeys_key_model` (Verus-only key-model assumption) | n/a |
| test_hash_set_struct_fails | not portable | fails only for lack of `obeys_key_model` | n/a |
| test_hash_map_with_view | not portable | `HashMapWithView` with a user `View` impl on struct keys | n/a |
| test_hash_set_with_view | not portable | `HashSetWithView` with a user `View` impl | n/a |
| test_hash_map_with_view_fails | not portable | `HashMapWithView` key-model precondition | n/a |
| test_hash_set_with_view_fails | not portable | `HashSetWithView` key-model precondition | n/a |
| test_string_hash_map | ported | `StringHashMap<i8>` -> `Dict[String, Int8]`; `reveal_strlit` dropped (Mojo literals transparent); gap (missing feature): "Dict keys must be integers or Bool" (String keys) | no |
| test_hash_map_deep_view | ported | `HashMap<u64, Vec<bool>>` -> `Dict[UInt64, List[Bool]]`; `m[k]@`, `deep_view()[k]` -> `m[k]`; gap (bug): the spec list literal `[True]` compared with a `List` Dict value is emitted as exec code (`Vec::new()`/`push` inside `requires`) -> Verus "cannot call function `Vec::new` with mode exec" | no |
| test_string_hash_set | ported | `StringHashSet` -> `Set[String]`; gap: "Set keys must be integers or Bool" | no |
| test_hash_map_keys | not portable | the invariant `items@ == iter.seq()[..iter.index()]` and the final `to_set()`/`no_duplicates()` need the iteration sequence, which Mojo specs cannot name | n/a |
| test_hash_map_values | not portable | as test_hash_map_keys, plus `m@.values()` (spec value set) | n/a |
| test_hash_map_iter | ported | `for (k, v) in m.iter()` -> `for e in m.items()`; the `iter.seq()` invariant is dropped (no counterpart; the Dict model relates each entry to the map directly); `contains_pair`/`kv_pairs().contains` -> `k in m and m[k] == v` | yes |
| test_hash_set_iter | not portable | needs `iter.seq()`/`remaining()` of the Set iterator in invariants and the final `to_set()` | n/a |
| test_hash_map_decreases | not portable | recursive enum through `HashMap<i64, Foo>`, `map_values`, `values().all`, `decreases` on a datatype | n/a |
