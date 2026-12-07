# mutable_params.rs

22 cases: 9 ported, 13 not portable. Ported verdicts matching Verus: 8/9.

Mapping: Rust by-value `mut x: u64` parameter -> Mojo `var x: UInt64` (owned) argument; in `@ensures`, `x`
is the value passed in (mojo2verus emits `mut x: u64`, same as Verus). `loop` -> `while True:`,
`exec_allows_no_decreases_clause` -> `@partial`; `loop_isolation(true)` cannot be expressed (mojo2verus
always emits `loop_isolation(false)`), but the expected failures are the same here. Closures with `mut`
params -> nested `def`s with `var` arguments. `fn cond() -> bool { true }` -> `@trusted` (opaque to callers,
like a Verus exec fn without `ensures`; otherwise mojo2verus' automatic spec twin makes `cond()` provably
true, which made 2 of the 6 failures in mutation_conditional_cases dead code).

| case | status | reason / notes | verdict match |
|---|---|---|---|
| mut_param_with_loops | ported | | yes |
| mut_param_on_closure_with_loops | ported | | yes |
| no_confusion_invariants_spec | not portable | atomic invariants / `opens_invariants` | n/a |
| no_confusion_unwind_spec | not portable | `no_unwind when` | n/a |
| no_confusion_ensures_recommend_check | ported | GAP (missing feature): `@proof` with a `var` (by-value mutable) argument rejected ("@spec/@proof functions take only immutable arguments") | no (expect fail, got translate failure) |
| no_confusion_ensures_recommend_check_closure | ported | | yes |
| no_confusion_decreases_clause | ported | | yes |
| mut_param_with_loops_iso_false | ported | | yes |
| mut_param_on_closure_with_loops_iso_false | ported | | yes |
| mutation_conditional_cases | ported | `cond()` `@trusted` (see above) | yes |
| mutation_nested_loop | ported | | yes |
| patterns_in_param_position_without_macro | not portable | tuple-pattern / `_` parameters, old `code!` syntax | n/a |
| param_patterns | not portable | destructuring parameter patterns, `impl Sized`, `ref x` params, tracked | n/a |
| param_patterns_false_postcondition | not portable | tuple-pattern parameter, `impl Sized` | n/a |
| wildcard_tracked_consumes_token | not portable | tracked tokens / Rust move error | n/a |
| param_patterns_async | not portable | parameter patterns in async fns, `verus_spec` attribute | n/a |
| wildcard_params_in_trait_methods | not portable | `_` params, Verus-generated `__verus_param_N` names | n/a |
| param_name_hygiene_items | not portable | Verus macro name hygiene | n/a |
| param_name_hygiene_variables | not portable | Verus macro name hygiene, `@` bindings | n/a |
| param_patterns_async_unsupported | not portable | Verus unsupported-feature error | n/a |
| param_patterns_unsupported | not portable | Verus unsupported-feature error (tracked / `&mut` patterns) | n/a |
| wildcard_param_assume_specification_unsupported | not portable | `assume_specification` | n/a |
