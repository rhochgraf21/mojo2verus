# recursion.rs

| case | status | reason / notes | verdict match |
|---|---|---|---|
| basic_correctness_expr | ported |  | yes |
| basic_correctness_expr_fail | ported |  | yes |
| basic_correctness_stmt | ported |  | yes |
| basic_correctness_stmt_fail | ported |  | yes |
| mutually_recursive_expressions | ported |  | yes |
| mutually_recursive_expressions_j | ported |  | yes |
| mutually_recursive_expressions_insufficient_fuel | ported |  | yes |
| mutually_recursive_expressions_insufficient_fuel_short_cycle | ported | `reveal_with_fuel(count_down_a, 2)` (mirrors `reveal`) | **no** — missing feature: `reveal_with_fuel` ("unknown function `reveal_with_fuel`") |
| mutually_recursive_expressions_insufficient_fuel_j | ported |  | yes |
| mutually_recursive_statements | ported |  | yes |
| mutually_recursive_statements_j | ported |  | yes |
| expr_decrease_fail_1 | ported |  | yes |
| stmt_decrease_fail | ported |  | yes |
| expr_wrong_decreases | ported |  | yes |
| expr_wrong_decreases_2 | ported |  | yes |
| expr_wrong_decreases_3 | ported |  | yes |
| expr_decrease_fail_2 | ported |  | yes |
| expr_decrease_fail_3 | ported |  | yes |
| mutual_expr_decrease_fail | ported |  | yes |
| mutual_stmt_decrease_fail | ported |  | yes |
| mutual_stmt_decrease2 | ported | nat `/ 2` as `// 2` | yes |
| mutual_stmt_decrease_fail2 | ported |  | yes |
| unit_expr_decrease_fail | not portable | spec fn returning `()` (the DSL spec bodies must return a value) | n/a |
| multidecrease1 | not portable | `decreases_to!` assertions | n/a |
| multidecrease1_fail1 | ported | lexicographic `@decreases(j, k)` | yes |
| multidecrease1_fail1_assert | not portable | `decreases_to!` | n/a |
| multidecrease1_fail2 | ported |  | yes |
| multidecrease1_fail2_assert | not portable | `decreases_to!` | n/a |
| multidecrease1_fail3 | ported |  | yes |
| multidecrease1_fail3_assert | not portable | `decreases_to!` | n/a |
| multidecrease1_fail4 | ported |  | yes |
| multidecrease1_fail5 | ported |  | yes |
| extra_dep_fail | not portable | `extra_dependency`, external_body proof fn | n/a |
| termination_checked_before_definition1 | ported |  | yes |
| termination_checked_before_definition2 | ported |  | yes |
| termination_checked_before_definition3 | ported |  | yes |
| termination_checked_before_definition4 | ported |  | yes |
| termination_checked_across_modules | not portable | Rust modules, `closed` spec fns | n/a |
| termination_checked_across_modules2 | not portable | Rust modules, `closed` spec fns | n/a |
| basic_decreases_by | not portable | `decreases_by` / `decreases_when` / `#[verifier(decreases_by)]` have no DSL counterpart | n/a |
| basic_decreases_by_int | not portable | `decreases_by` / `decreases_when` / `#[verifier(decreases_by)]` have no DSL counterpart | n/a |
| basic_decreases_by_int_fail1 | not portable | `decreases_by` / `decreases_when` / `#[verifier(decreases_by)]` have no DSL counterpart | n/a |
| basic_decreases_by_int_fail2 | not portable | `decreases_by` / `decreases_when` / `#[verifier(decreases_by)]` have no DSL counterpart | n/a |
| basic_decreases_by_int_fail3 | not portable | `decreases_by` / `decreases_when` / `#[verifier(decreases_by)]` have no DSL counterpart | n/a |
| basic_decreases_by_int_fail4 | not portable | `decreases_by` / `decreases_when` / `#[verifier(decreases_by)]` have no DSL counterpart | n/a |
| basic_decreases_by_int_fail5 | not portable | `decreases_by` / `decreases_when` / `#[verifier(decreases_by)]` have no DSL counterpart | n/a |
| basic_decreases_by_int_fail6_requires | not portable | `decreases_by` / `decreases_when` / `#[verifier(decreases_by)]` have no DSL counterpart | n/a |
| basic_decreases_by_int_fail6_ensures | not portable | `decreases_by` / `decreases_when` / `#[verifier(decreases_by)]` have no DSL counterpart | n/a |
| basic_decreases_by_int_fail7 | not portable | `decreases_by` / `decreases_when` / `#[verifier(decreases_by)]` have no DSL counterpart | n/a |
| basic_decreases_by_int_fail8 | not portable | `decreases_by` / `decreases_when` / `#[verifier(decreases_by)]` have no DSL counterpart | n/a |
| basic_decreases_by_int_fail9 | not portable | `decreases_by` / `decreases_when` / `#[verifier(decreases_by)]` have no DSL counterpart | n/a |
| basic_decreases_by_int_fail10 | not portable | `decreases_by` / `decreases_when` / `#[verifier(decreases_by)]` have no DSL counterpart | n/a |
| basic_decreases_by_int_fail11 | not portable | `decreases_by` / `decreases_when` / `#[verifier(decreases_by)]` have no DSL counterpart | n/a |
| basic_decreases_by_int_fail12 | not portable | `decreases_by` / `decreases_when` / `#[verifier(decreases_by)]` have no DSL counterpart | n/a |
| basic_decreases_by_int_fail13 | not portable | `decreases_by` / `decreases_when` / `#[verifier(decreases_by)]` have no DSL counterpart | n/a |
| basic_decreases_by_int_fail14 | not portable | `decreases_by` / `decreases_when` / `#[verifier(decreases_by)]` have no DSL counterpart | n/a |
| basic_decreases_by_int_fail15 | not portable | `decreases_by` / `decreases_when` / `#[verifier(decreases_by)]` have no DSL counterpart | n/a |
| proof_decreases_by_int | not portable | `decreases_by` / `decreases_when` / `#[verifier(decreases_by)]` have no DSL counterpart | n/a |
| proof_decreases_by_int2 | not portable | `decreases_by` / `decreases_when` / `#[verifier(decreases_by)]` have no DSL counterpart | n/a |
| proof_decreases_by_int_fail | not portable | `decreases_by` / `decreases_when` / `#[verifier(decreases_by)]` have no DSL counterpart | n/a |
| proof_decreases_by_self_1_pass | not portable | `decreases_by` / `decreases_when` / `#[verifier(decreases_by)]` have no DSL counterpart | n/a |
| proof_decreases_when_ok | not portable | `decreases_by` / `decreases_when` / `#[verifier(decreases_by)]` have no DSL counterpart | n/a |
| proof_decreases_when_fail | not portable | `decreases_by` / `decreases_when` / `#[verifier(decreases_by)]` have no DSL counterpart | n/a |
| proof_decreases_when_fail2_ok | not portable | `inline_air_stmt` (AIR) | n/a |
| proof_decreases_when_fail2 | not portable | `inline_air_stmt` (AIR) | n/a |
| const_generics_decreases | not portable | `inline_air_stmt`, `via` decreases_by, const generics | n/a |
| proof_decreases_recommends_fail | not portable | old-style `recommends(...)` statement inside a spec body | n/a |
| mutable_reference_no_decreases | ported | `exec_allows_no_decreases_clause` as `@partial` | yes |
| mutable_reference_decreases_1 | ported | `@partial` | yes |
| mutable_reference_decreases_2_pass | ported | `@partial`, `decreases *old(s)` as `@decreases(old(s))` | **no** — missing feature: `old(s)` in `@decreases` ("old() is only meaningful in @ensures") |
| mutable_reference_decreases_2_fail | ported | `@decreases(old(s))` | **no** — missing feature: `old(s)` in `@decreases` ("old() is only meaningful in @ensures") |
| exec_no_decreases | not portable | `decreases_by` | n/a |
| decreases_by_other_module_1_regression_249 | not portable | `decreases_by` / `decreases_when` / `#[verifier(decreases_by)]` have no DSL counterpart | n/a |
| decreases_by_other_module_2 | not portable | `decreases_by` / `decreases_when` / `#[verifier(decreases_by)]` have no DSL counterpart | n/a |
| decreases_by_lemma_with_return_stmt_fails | not portable | `decreases_by` / `decreases_when` / `#[verifier(decreases_by)]` have no DSL counterpart | n/a |
| decreases_by_lemma_with_loop_fails | not portable | `decreases_by` / `decreases_when` / `#[verifier(decreases_by)]` have no DSL counterpart | n/a |
| decreases_by_lemma_with_assert_false_fails | not portable | `decreases_by` / `decreases_when` / `#[verifier(decreases_by)]` have no DSL counterpart | n/a |
| decreases_on_non_recursive_generic_datatype_regression_315 | not portable | recursive generic datatype with `Box<Option<Node<V>>>`, `decreases(self)` statement | n/a |
| decrease_through_seq | not portable | structural decreases through recursive datatypes (`Box`, `Seq`, `Map`, `spec_fn`, `IMap`); no recursive datatypes in mojo2verus | n/a |
| decrease_through_map | not portable | structural decreases through recursive datatypes (`Box`, `Seq`, `Map`, `spec_fn`, `IMap`); no recursive datatypes in mojo2verus | n/a |
| decrease_through_my_map_map | not portable | structural decreases through recursive datatypes (`Box`, `Seq`, `Map`, `spec_fn`, `IMap`); no recursive datatypes in mojo2verus | n/a |
| decrease_through_my_map_imap | not portable | structural decreases through recursive datatypes (`Box`, `Seq`, `Map`, `spec_fn`, `IMap`); no recursive datatypes in mojo2verus | n/a |
| decrease_through_function | not portable | structural decreases through recursive datatypes (`Box`, `Seq`, `Map`, `spec_fn`, `IMap`); no recursive datatypes in mojo2verus | n/a |
| decrease_through_function_fails | not portable | structural decreases through recursive datatypes (`Box`, `Seq`, `Map`, `spec_fn`, `IMap`); no recursive datatypes in mojo2verus | n/a |
| decrease_through_function_bad | not portable | structural decreases through recursive datatypes (`Box`, `Seq`, `Map`, `spec_fn`, `IMap`); no recursive datatypes in mojo2verus | n/a |
| decrease_through_my_fun | not portable | structural decreases through recursive datatypes (`Box`, `Seq`, `Map`, `spec_fn`, `IMap`); no recursive datatypes in mojo2verus | n/a |
| decrease_through_abstract_type | not portable | modules, `closed` spec fns, recursive enum, `decreases_to!` | n/a |
| height_intrinsic | not portable | recursive enum with `Box`, `decreases_to!` | n/a |
| height_intrinsic_mode | not portable | `decreases_to!` | n/a |
| datatype_height_axiom_checks_the_variant | not portable | recursive enum `Cons(Box<List>)` (no recursive datatypes in mojo2verus) | n/a |
| mutual_recursion_result_incompleteness_regression_564_1 | not portable | `spec const`, `Ghost<Seq<Entry>>`, `arbitrary()`, `seq![]`, decreases_by | n/a |
| mutual_recursion_result_incompleteness_regression_564_2 | not portable | `spec const`, `arbitrary()`, spec-level `Seq` construction (`seq![]`, `push`) | n/a |
| decreases_inside_closure | not portable | spec fns returning `spec_fn` closures | n/a |
| decreases_inside_choose | ported | `choose(Int, lambda i: f(i))` | **no** — missing feature: `choose` ("unknown function `choose`") |
| decreases_in_pure_exp | not portable | applied spec closure `(\|b\| b)(f(n))` | n/a |
| decreases_checks_assert_by | not portable | `via` / `#[via_fn]` | n/a |
| decreases_checks_preconditions | not portable | `via` / `#[via_fn]` | n/a |
| lemma_not_proved_by_impossible_fun | not portable | `decreases ... via` decreases_by | n/a |
| lemma_not_proved_by_impossible_fun2 | not portable | `decreases ... via` decreases_by | n/a |
| lemma_decreases_vec_seq_len | not portable | recursive datatypes through `Seq<Box<S>>`/`Vec<Box<V>>`, `Seq::new`, `decreases_to!`, `Ghost` | n/a |
| lemma_decreases_call_in_closure_help | not portable | recursive enums through `Vec`, `Seq::new` closures | n/a |
| lemma_decreases_call_outside_closure_no_help | not portable | `macro_rules!`, spec closures | n/a |
| lemma_decreases_poly | not portable | `decreases_to!` on generic references | n/a |
| commas_in_spec_sigs_github_issue947 | not portable | `via`, `when` clauses | n/a |
| decreases_proof_that_uses_broadcast_with_trait_bound | not portable | `broadcast proof fn`, trait spec fns | n/a |
| has_type_for_recursive_call | not portable | recursive generic datatype `Link<K>(Option<Box<Node<K>>>)`, `Set` | n/a |
| lemma_decreases_generic | not portable | `decreases s` on a generic `Seq<T>` (structural decreases on sequences, `drop_last`) | n/a |
| lemma_decreases_generic_fail | not portable | `Set<A>`, `when` clause, `s.choose()` | n/a |
| lemma_decreases_option | not portable | recursive `Option<Box<S>>`, `loop decreases` | n/a |
| recursive_lock_ok | not portable | atomic invariants, `PPtr`, tracked | n/a |
| recursion_through_cloned_tuple | not portable | Rust `Clone` impl cycle | n/a |
| recursive_through_struct_with_invariants_ok | not portable | `struct_with_invariants!`, atomics, `PCell` | n/a |
| decreases_by_non_unit_return | not portable | `decreases ... via`, `-> !` | n/a |
