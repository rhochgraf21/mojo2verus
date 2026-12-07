# triggers.rs

| case | status | reason / notes | verdict match |
|---|---|---|---|
| test_trigger_block_regression_121_1 | not portable | struct with recursive `Seq<Box<Node>>` field, `let` inside a quantifier body | n/a |
| test_trigger_block_regression_121_2 | not portable | struct with recursive `Seq<Box<Node>>` field, `let` inside a quantifier body | n/a |
| test_ok_arith_trigger | ported | uninterp spec fns as `@spec @trusted` with a `...` body | yes |
| test_mul_distrib_pass | ported |  | yes |
| test_mul_distrib_forall_ok | ported | empty-body `assert forall ... by {}` as `prove(forall(...))` | yes |
| test_mul_distrib_forall_ok2 | ported |  | yes |
| test_arith_function_trigger | ported | uninterp spec fns as `@spec @trusted` with a `...` body | yes |
| test_arith_function_trigger_fail | ported | uninterp spec fns as `@spec @trusted` with a `...` body | yes |
| test_arith_with_inline | not portable | `#[verifier(inline)]` has no counterpart | n/a |
| test_arith_and_ord | ported |  | yes |
| test_arith_auto1 | ported | uninterp spec fns as `@spec @trusted` with a `...` body; Verus int `i / 2` as `i // 2` | **no** — got ok: Mojo `//` is translated to a prelude floor-division spec function, which Verus accepts as a trigger (Verus builtin `/` is not) |
| test_arith_auto2 | ported | uninterp spec fns as `@spec @trusted` with a `...` body | yes |
| test_arith_auto3 | ported |  | **no** — missing feature: `>>` in specs ("`>>` in a spec") |
| test_arith_auto4 | ported |  | yes (but for the wrong reason: rejected at translate because `>>` is unsupported in specs) |
| test_arith_auto5 | ported |  | **no** — missing feature: `>>` in specs ("`>>` in a spec") |
| test_arith_assert_by | not portable | `assert forall ... by { assert(..) by(nonlinear_arith); }` body uses the bound variables; the DSL has no assert-forall body | n/a |
| test_arith_assert_by_nat | not portable | same as test_arith_assert_by | n/a |
| test_bitwise_trigger | ported | uninterp spec fns as `@spec @trusted` with a `...` body | **no** — missing feature: `>>` in specs ("`>>` in a spec") |
| test_recommends_regression_163 | ported | uninterp spec fns as `@spec @trusted` with a `...` body | yes |
| test_spec_index_trigger_regression_262 | ported | uninterp spec fns as `@spec @trusted` with a `...` body | yes |
| test_arith_variables_with_same_names | not portable | spec closure `let ranking_pred = \|n\| a(n)` (the point of the regression) | n/a |
| test_trigger_on_lambda_1 | not portable | `spec_fn` parameters and closures | n/a |
| test_trigger_on_lambda_3 | not portable | `spec_fn` closures, generic struct impl | n/a |
| test_no_trigger_on_lambda | not portable | `spec_fn` closures | n/a |
| test_trigger_all | not portable | `#![all_triggers]` has no counterpart | n/a |
| test_with_trigger | not portable | trait spec method implemented for `u8` | n/a |
| test_broadcast_arith_trigger | not portable | `broadcast proof fn` | n/a |
| test_nested | ported | uninterp spec fns as `@spec @trusted` with a `...` body | yes |
| test_self_in_trigger_in_clone_issue1347 | not portable | `Clone` impl, recursive `Option<Box<Node>>`, `Map` | n/a |
| test_lets_and_nested_quantifiers_issue1347 | not portable | `let` inside a quantifier body (lambda bodies are expressions) | n/a |
| test_broadcast_all_triggers | not portable | `broadcast proof fn`, `#![all_triggers]` | n/a |
| test_broadcast_all_trigger_ext_eq | not portable | `broadcast proof fn`, generic `Set<A>` | n/a |
| issue2342 | not portable | spec fn returning a `spec_fn` closure, `#[verifier::inline]` | n/a |
| issue2342_2 | not portable | `match` inside a quantifier body, `#[verifier::inline]` | n/a |
| issue2123 | not portable | `ISet::new`, struct-like enum variants, `Result` | n/a |
| trigger_with_mixed_outer_quantifier_inner_closure | not portable | spec closures | n/a |
| test_strslice_get_char_trigger_instantiation | not portable | `&str` / `strslice_*` specs, broadcast | n/a |
| test_strslice_get_char_trigger_nested | not portable | `&str` / `strslice_*`, broadcast | n/a |
| test_strslice_get_char_trigger_membership_bounds | not portable | `&str` / `strslice_*`, broadcast | n/a |
