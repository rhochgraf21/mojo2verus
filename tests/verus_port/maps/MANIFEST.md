# maps.rs

12 cases: 8 ported (0 verdicts match), 4 not portable.

| case | status | reason / notes | verdict match |
|---|---|---|---|
| test_map_from_set | ported | `Set::empty().insert(..)` -> ghost `{1, 2, 3}`; `Map::new(s, \|k\| e)` -> dict comprehension `{k: e for k in s}`; gap (missing feature): "unsupported: dict literal / empty braces" (no spec Map values: dict literals/comprehensions in ghost code) | no |
| test1 | ported | as above plus `map![..]` -> dict literal, `equal`/`=~=` -> `==`; gap: "unsupported: dict literal / empty braces" | no |
| test1_fails1 | ported | same gap | no |
| test1_fails2 | ported | same gap | no |
| test1_fails_subtype | not portable | Rust type error `Map<nat, int>` vs `Map<int, int>`; spec-only `nat` key types have no Mojo Dict counterpart | n/a |
| test1_fails_eq | not portable | depends on disabling `auto_ext_equal`; Mojo spec `==` on Dict is always extensional | n/a |
| map_contains | ported (5a acceptance) | `map![..]` -> ghost dict literal `{10: 100, 20: 200}`; `contains_value(v)` -> its vstd definition `exists(Int, lambda k: trigger(k in m) and m[k] == v)` (`v in d.values()` is not valid Mojo); needs (5a) spec Map dict literals; currently translate failure "unsupported: dict literal / empty braces"; risk: the existential witness comes from `group_map_extra` lemmas in Verus | no |
| map_insert_implies_contains | ported | not 5a: `m: Map<int, int>` -> owned exec `var m: Dict[Int, Int]`, the functional `insert` chain -> `m[k] = v`; `contains_value` -> `exists(..)`; gap (missing feature): no counterpart of `group_map_extra`'s witness lemmas, so `exists(Int, lambda k: trigger(k in m) and m[k] == 4)` is not proved (verus failure, 1 error; a `prove(3 in m and m[3] == 4)` hint makes it verify) | no |
| map_overwrite | ported (5a acceptance) | `map![1 => 1, 2 => 3].insert(1, 2).insert(2, 4)` -> exec `Dict[Int, Int]` dict literal `{1: 1, 2: 3}` then `m[1] = 2; m[2] = 4`; `m.insert(1, 3)` -> `m[1] = 3`; `contains_value` -> `exists(..)`; needs (5a) Dict literals in exec code; currently translate failure "unsupported: dict literal / empty braces"; risk: witnesses as in map_insert_implies_contains | no |
| set_choose_regression_408 | ported | `Set<nat>` -> `Set[nat]`, `m.choose()` -> `choose(nat, lambda a: a in m)`; gap (missing feature): "Set keys must be integers or Bool" for a spec `nat` element type | no |
| tracked_union_map_spec_input | not portable | tracked/mode checking (`tracked_union_prefer_right`) | n/a |
| tracked_union_imap_spec_input | not portable | tracked/mode checking, `IMap` | n/a |
