# loops_havoc.rs

12 cases: 9 ported, 3 not portable. Ported verdicts matching Verus: 8/9.

Tuples -> `@fieldwise_init` structs (`P(a, b)`, nested `Q(l: P, r: P)`); `x.1 = 5` -> `x.b = 5`. `let mut x = x;` /
`mut a` by-value params -> `var` params. `cond()` is `@trusted` (opaque) because a Verus exec fn without `ensures` is
opaque to callers, while mojo2verus would give a pure `cond()` a spec twin and make `while cond()` provably infinite.

| case | status | reason / notes | verdict match |
|---|---|---|---|
| test_field_havocing0 | ported | **legitimate difference (loop isolation)**: fn `test` is `loop_isolation(true)` in Verus and fails inside the loop; mojo2verus always uses isolation off, so it verifies (got fail 2, Verus fail 3) | no |
| test_field_havocing_box_with_allocator | not portable | `Box<Pair, A: Allocator>` field havoc through a box with a custom allocator | n/a |
| test_field_havocing1 | ported |  | yes |
| test_field_havocing2 | ported |  | yes |
| test_field_havocing3 | ported |  | yes |
| test_enum | not portable | enum with `match` + `ref mut` payload bindings and `->` field access | n/a |
| test_enum2 | not portable | same (`ref mut` match bindings on enum payloads, `is` variant tests) | n/a |
| test_nested | ported |  | yes |
| test_nested2 | ported |  | yes |
| test_nested3 | ported |  | yes |
| test_nested4_test_havoc_set_merge | ported |  | yes |
| test_nested5_test_havoc_set_merge | ported |  | yes |
