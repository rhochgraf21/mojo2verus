# mut_refs_loops.rs

29 cases: 5 ported, 24 not portable. Ported verdicts matching Verus: 5/5.

Mapping: `a: &mut u64` -> `mut a: UInt64` (`*final(a)` -> `a`); `&mut (u64, u64)` -> `mut a: Tuple[UInt64, UInt64]`
(`a.0 = v` -> `a[0] = v`); a tuple of mutable references `(&mut u64, &mut u64)` -> two `mut` arguments.
`loop` -> `while True:`, `exec_allows_no_decreases_clause` -> `@partial`; `loop_isolation(true)` cannot be
expressed (mojo2verus always emits `loop_isolation(false)`). `cond()` is `@trusted` (opaque, as in Verus).

| case | status | reason / notes | verdict match |
|---|---|---|---|
| control_flow_loops | not portable | `&mut` local (`let x_ref = &mut x`) and `has_resolved` / prophecy resolution points; Mojo has no first-class mutable references in locals | n/a |
| control_flow_loops_nested | not portable | `&mut` local (`let x_ref = &mut x`) and `has_resolved` / prophecy resolution points; Mojo has no first-class mutable references in locals | n/a |
| control_flow_while_loops | not portable | `&mut` local (`let x_ref = &mut x`) and `has_resolved` / prophecy resolution points; Mojo has no first-class mutable references in locals | n/a |
| loop_vs_while_loop | not portable | `&mut` local (`let x_ref = &mut x`) and `has_resolved` / prophecy resolution points; Mojo has no first-class mutable references in locals | n/a |
| loops_resolve_depends_on_condition_branch | not portable | `&mut` local (`let x_ref = &mut x`) and `has_resolved` / prophecy resolution points; Mojo has no first-class mutable references in locals | n/a |
| loops_resolve_depends_on_condition_branch2 | not portable | `&mut` local (`let x_ref = &mut x`) and `has_resolved` / prophecy resolution points; Mojo has no first-class mutable references in locals | n/a |
| control_flow_while_loops_nested | not portable | `&mut` local (`let x_ref = &mut x`) and `has_resolved` / prophecy resolution points; Mojo has no first-class mutable references in locals | n/a |
| for_loops | not portable | `&mut` local (`let x_ref = &mut x`) and `has_resolved` / prophecy resolution points; Mojo has no first-class mutable references in locals | n/a |
| for_loops_loop_isolation_false | not portable | `&mut` local (`let x_ref = &mut x`) and `has_resolved` / prophecy resolution points; Mojo has no first-class mutable references in locals | n/a |
| while_loops_with_mutation_in_condition | not portable | `&mut` local (`let x_ref = &mut x`) and `has_resolved` / prophecy resolution points; Mojo has no first-class mutable references in locals | n/a |
| future_preserved_in_loop | ported | | yes |
| future_preserved_in_loop_nested | ported | tuple of `&mut` -> two `mut` args | yes |
| future_preserved_in_loop_fails1 | not portable | re-seats a `mut a: &mut u64` parameter to another reference (`a = leak_ref()`, `&'a mut` return); Mojo `mut` arguments cannot be re-bound to another place | n/a |
| future_preserved_in_loop_needs_inv | not portable | re-seats a `mut a: &mut u64` parameter to another reference (`a = leak_ref()`, `&'a mut` return); Mojo `mut` arguments cannot be re-bound to another place | n/a |
| future_preserved_in_loop_fails2 | not portable | re-seats a `mut a: &mut u64` parameter to another reference (`a = leak_ref()`, `&'a mut` return); Mojo `mut` arguments cannot be re-bound to another place | n/a |
| future_preserved_in_loop_fails3 | not portable | re-seats a `mut a: &mut u64` parameter to another reference (`a = leak_ref()`, `&'a mut` return); Mojo `mut` arguments cannot be re-bound to another place | n/a |
| future_preserved_in_loop_fails4 | not portable | re-seats a `mut a: &mut u64` parameter to another reference (`a = leak_ref()`, `&'a mut` return); Mojo `mut` arguments cannot be re-bound to another place | n/a |
| no_iso_future_preserved_in_loop_nested | ported | | yes |
| no_iso_future_preserved_in_loop_fails1 | not portable | re-seats a `mut a: &mut u64` parameter to another reference (`a = leak_ref()`, `&'a mut` return); Mojo `mut` arguments cannot be re-bound to another place | n/a |
| no_iso_future_preserved_in_loop_needs_inv | not portable | re-seats a `mut a: &mut u64` parameter to another reference (`a = leak_ref()`, `&'a mut` return); Mojo `mut` arguments cannot be re-bound to another place | n/a |
| no_iso_future_preserved_in_loop_fails2 | not portable | re-seats a `mut a: &mut u64` parameter to another reference (`a = leak_ref()`, `&'a mut` return); Mojo `mut` arguments cannot be re-bound to another place | n/a |
| no_iso_future_preserved_in_loop_fails3 | not portable | re-seats a `mut a: &mut u64` parameter to another reference (`a = leak_ref()`, `&'a mut` return); Mojo `mut` arguments cannot be re-bound to another place | n/a |
| no_iso_future_preserved_in_loop_fails4 | not portable | re-seats a `mut a: &mut u64` parameter to another reference (`a = leak_ref()`, `&'a mut` return); Mojo `mut` arguments cannot be re-bound to another place | n/a |
| closure_future_preserved_in_loop | ported | nested `def`s | yes |
| closure_future_preserved_in_loop_fails1 | not portable | re-seats a `mut a: &mut u64` parameter to another reference (`a = leak_ref()`, `&'a mut` return); Mojo `mut` arguments cannot be re-bound to another place (closure parameter) | n/a |
| closure_future_preserved_in_loop_fails2 | not portable | re-seats a `mut a: &mut u64` parameter to another reference (`a = leak_ref()`, `&'a mut` return); Mojo `mut` arguments cannot be re-bound to another place (closure parameter) | n/a |
| no_iso_closure_future_preserved_in_loop | ported | | yes |
| no_iso_closure_future_preserved_in_loop_fails1 | not portable | re-seats a `mut a: &mut u64` parameter to another reference (`a = leak_ref()`, `&'a mut` return); Mojo `mut` arguments cannot be re-bound to another place (closure parameter) | n/a |
| no_iso_closure_future_preserved_in_loop_fails2 | not portable | re-seats a `mut a: &mut u64` parameter to another reference (`a = leak_ref()`, `&'a mut` return); Mojo `mut` arguments cannot be re-bound to another place (closure parameter) | n/a |
