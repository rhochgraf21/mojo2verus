# exec_closures.rs

112 cases: 41 ported, 71 not portable; 27/41 ported verdicts match Verus.

| case | status | reason / notes | verdict match |
|---|---|---|---|
| basic_test | ported | gap (missing): no `f.ensures(args, r)` spec builtin for closures | no (expect ok, got translate failure) |
| test_ensures_fail | ported |  | yes (expect fail 1, got fail 1) |
| test_ensures_fail_return_stmt | ported |  | yes (expect fail 1, got fail 1) |
| test_assert_requires_fail | ported |  | yes (expect fail 1, got fail 1) |
| test_assert_not_ensures_fail | ported | gap (missing): no `f.ensures(args, r)` spec builtin for closures | no (expect fail 1, got translate failure) |
| test_call_requires_fail | ported |  | yes (expect fail 1, got fail 1) |
| test_call_ensures_fail | ported |  | yes (expect fail 1, got fail 1) |
| test_loop_forever | ported | `exec_allows_no_decreases_clause` as `@partial` | yes (expect ok, got ok) |
| test_requires_is_about_external_var | ported | `@partial`; `b` captured with `{b}` | yes (expect ok, got ok) |
| test_pattern_in_closure_parameter | not portable | destructuring patterns in closure parameters (Mojo parameters are plain names) | n/a |
| test_pattern_implicit_mut_ref_unsupported | not portable | Verus limitation error on `ref mut` closure-parameter patterns | n/a |
| test_pattern_explicit_mut_ref_unsupported | not portable | Verus limitation error on `ref mut` closure-parameter patterns | n/a |
| test_pattern_nested_mut_ref_unsupported | not portable | Verus limitation error on `ref mut` closure-parameter patterns | n/a |
| test_pattern_call_requires_fail | not portable | tuple pattern in closure parameter | n/a |
| test_pattern_ensures_fail | not portable | tuple pattern in closure parameter | n/a |
| test_pattern_explicit_mut_deref | not portable | `&mut (x, y)` pattern in closure parameter | n/a |
| test_pattern_explicit_mut_deref_requires_fail | not portable | `&mut (x, y)` pattern in closure parameter | n/a |
| test_pattern_implicit_shared_ref | not portable | `(x, y): &(u64, u64)` pattern (match ergonomics) | n/a |
| test_pattern_implicit_shared_ref_requires_fail | not portable | `(x, y): &(u64, u64)` pattern (match ergonomics) | n/a |
| test_pattern_at_binding | not portable | `whole @ (x, y)` pattern | n/a |
| test_pattern_at_binding_ensures_fail | not portable | `whole @ (x, y)` pattern | n/a |
| test_pattern_nested_rest | not portable | struct pattern with `..` rest in closure parameter | n/a |
| test_pattern_nested_rest_requires_fail | not portable | struct pattern with `..` rest in closure parameter | n/a |
| test_pattern_non_copy | not portable | struct pattern moving non-Copy fields in closure parameter | n/a |
| test_pattern_non_copy_ensures_fail | not portable | struct pattern moving non-Copy fields in closure parameter | n/a |
| basic_test_2_args | ported | gap (missing): no `f.ensures(args, r)` spec builtin for closures | no (expect ok, got translate failure) |
| test_ensures_fail_2_args | ported |  | yes (expect fail 1, got fail 1) |
| test_ensures_fail_return_stmt_2_args | ported |  | yes (expect fail 1, got fail 1) |
| test_assert_requires_fail_2_args | ported |  | yes (expect fail 1, got fail 1) |
| test_assert_not_ensures_fail_2_args | ported | gap (missing): no `f.ensures(args, r)` spec builtin for closures | no (expect fail 1, got translate failure) |
| test_call_requires_fail_2_args | ported |  | yes (expect fail 1, got fail 1) |
| test_call_ensures_fail_2_args | ported |  | yes (expect fail 1, got fail 1) |
| basic_test_0_args | ported | gap (missing): no `f.ensures(args, r)` spec builtin for closures; `uninterp spec fn goo` as an unrevealed `@opaque` spec fn | no (expect ok, got translate failure) |
| test_ensures_fail_0_args | ported |  | yes (expect fail 1, got fail 1) |
| test_ensures_fail_return_stmt_0_args | ported | gap (bug): a bare `return` in a nested `def` returning None is rejected (`expression statement without effect`) | no (expect fail 1, got translate failure) |
| test_assert_requires_fail_0_args | ported |  | yes (expect fail 1, got fail 1) |
| test_assert_not_ensures_fail_0_args | ported | gap (missing): no `f.ensures(args, r)` spec builtin for closures | no (expect fail 1, got translate failure) |
| test_call_requires_fail_0_args | ported |  | yes (expect fail 1, got fail 1) |
| test_call_ensures_fail_0_args | ported |  | yes (expect fail 1, got fail 1) |
| pass_closure_via_typ_param | ported | gap (missing): no `f.ensures(args, r)` spec builtin for closures (and `t.requires` under a quantifier) | no (expect ok, got translate failure) |
| pass_closure_via_typ_param_fn_once | not portable | FnOnce closure kind (Mojo has a single function-type kind; the program would duplicate pass_closure_via_typ_param) | n/a |
| pass_closure_via_typ_param_fn_mut | not portable | FnMut closure kind with `let mut t = t` | n/a |
| construct_exec_closure_in_spec_code_fail | not portable | spec_fn vs exec closure mode errors (Verus modes) | n/a |
| call_exec_closure_in_spec_code_fail | not portable | spec_fn vs exec closure mode errors (Verus modes) | n/a |
| construct_fn_spec_in_exec_code_fail | not portable | spec_fn vs exec closure mode errors (Verus modes) | n/a |
| call_fn_spec_in_exec_code_fail | not portable | spec_fn vs exec closure mode errors (Verus modes) | n/a |
| call_closure_requires_in_exec_code_fail | not portable | spec_fn vs exec closure mode errors (Verus modes) | n/a |
| call_closure_ensures_in_exec_code_fail | not portable | spec_fn vs exec closure mode errors (Verus modes) | n/a |
| ens_type_doesnt_match | not portable | Verus `ensures(\|b: bool\| ..)` closure syntax type error | n/a |
| mode_check_requires | not portable | mode checking of closure specs (exec fn in spec / spec fn in exec) | n/a |
| mode_check_ensures | not portable | mode checking of closure specs (exec fn in spec / spec fn in exec) | n/a |
| mode_check_return_value | not portable | mode checking of closure specs (exec fn in spec / spec fn in exec) | n/a |
| mode_check_return_stmt | not portable | mode checking of closure specs (exec fn in spec / spec fn in exec) | n/a |
| while_loop_inside_closure | ported |  | yes (expect fail 1, got fail 1) |
| test_calls_in_assignments_to_mut_var | ported |  | yes (expect ok, got ok) |
| test_calls_in_assignments_to_mut_var_fail | ported |  | yes (expect fail 1, got fail 1) |
| test_calls_as_sub_expression | ported |  | yes (expect ok, got ok) |
| test_calls_as_sub_expression_fail | ported |  | yes (expect fail 1, got fail 1) |
| old_works_for_params_from_outside_the_closure | ported | gap (missing): `old(b)` of the enclosing function's `mut` argument inside a nested def | no (expect ok, got translate failure) |
| old_for_closure_param_error | not portable | Rust type error for `old` on a closure parameter | n/a |
| callee_is_computed_expression | not portable | #[ignore]d in Verus (closures cast to fn pointers) | n/a |
| callee_is_computed_expression_with_loop | not portable | closures stored in `Option`s and chosen by an `if` expression as callee, `fun1->0.requires` | n/a |
| name_collisions | ported | test8/test9: `x == 5 && { let x = y; x != 5 }` inlined as `x == 5 and y != 5` | yes (expect fail 7, got fail 7) |
| return_unit | ported | gap (missing): no `f.ensures(args, r)` spec builtin for closures | no (expect ok, got translate failure) |
| closure_is_dead_end | ported |  | yes (expect fail 1, got fail 1) |
| exec_closure_spec_param_error | not portable | `#[verifier::spec]`/`proof` closure parameter modes | n/a |
| exec_closure_proof_param_error | not portable | `#[verifier::spec]`/`proof` closure parameter modes | n/a |
| disallowed_mut_capture1 | not portable | tests a Verus limitation (closures capturing `&mut`); Mojo `{mut a}` captures are supported by mojo2verus by design | n/a |
| disallowed_mut_capture2 | not portable | tests a Verus limitation (closures capturing `&mut`); Mojo `{mut a}` captures are supported by mojo2verus by design | n/a |
| disallowed_mut_capture3 | not portable | tests a Verus limitation (closures capturing `&mut`); Mojo `{mut a}` captures are supported by mojo2verus by design | n/a |
| disallowed_mut_capture4 | not portable | tests a Verus limitation (closures capturing `&mut`); Mojo `{mut a}` captures are supported by mojo2verus by design | n/a |
| disallowed_mut_capture5 | not portable | tests a Verus limitation (closures capturing `&mut`); Mojo `{mut a}` captures are supported by mojo2verus by design | n/a |
| disallowed_mut_capture6 | not portable | tests a Verus limitation (closures capturing `&mut`); Mojo `{mut a}` captures are supported by mojo2verus by design | n/a |
| disallowed_mut_capture7 | not portable | tests a Verus limitation (closures capturing `&mut`); Mojo `{mut a}` captures are supported by mojo2verus by design | n/a |
| disallowed_mut_capture8 | not portable | tests a Verus limitation (closures capturing `&mut`); Mojo `{mut a}` captures are supported by mojo2verus by design | n/a |
| mut_internal_to_closure_is_okay | ported |  | yes (expect ok, got ok) |
| disallowed_mut_capture_nested | not portable | tests a Verus limitation (closures capturing `&mut`); Mojo `{mut a}` captures are supported by mojo2verus by design | n/a |
| disallowed_mut_capture_nested2 | not portable | tests a Verus limitation (closures capturing `&mut`); Mojo `{mut a}` captures are supported by mojo2verus by design | n/a |
| closure_depends_on_type_param | ported | gap (design): generic functions are verified only per instantiation; an uninstantiated generic body is never checked (verifies trivially) | yes (expect ok, got ok) |
| closure_params_type_invariants_issue457 | ported |  | yes (expect ok, got ok) |
| error_msg_use_external_type_closure_param | not portable | `#[verifier(external)]` types | n/a |
| error_msg_use_external_type_closure_ret | not portable | `#[verifier(external)]` types | n/a |
| right_decorations_for_tuple_arg | not portable | quantifier `forall \|x, y\|` over a generic type `T` (spec binders are Int only) | n/a |
| ref_decoration_in_type_params_issue619 | not portable | tests Rust `&F` decorations on Fn/FnOnce type params (`t.ensures`, `&T` closures) | n/a |
| no_impl_fn_once | not portable | implementing Fn/FnMut/FnOnce traits | n/a |
| no_impl_fn_mut | not portable | implementing Fn/FnMut/FnOnce traits | n/a |
| no_impl_fn | not portable | implementing Fn/FnMut/FnOnce traits | n/a |
| tracked_variables_captured_by_closures_send | not portable | tracked values / Send / Sync (Rust ownership & thread-safety errors) | n/a |
| tracked_consume_nested | not portable | tracked values / Send / Sync (Rust ownership & thread-safety errors) | n/a |
| tracked_consume_ghost | not portable | tracked/ghost variables captured by `move` closures | n/a |
| param_boxing_issue1725 | not portable | lifetime-parameterized struct in a closure parameter (Rust lifetimes) | n/a |
| send_capture_tracked | not portable | tracked values / Send / Sync (Rust ownership & thread-safety errors) | n/a |
| sync_capture_tracked | not portable | tracked values / Send / Sync (Rust ownership & thread-safety errors) | n/a |
| test_verus_capture_is_more_precise | not portable | Rust 2021 disjoint-field capture / borrow-checker precision | n/a |
| test_verus_capture_is_more_precise_fail | not portable | Rust borrow/lifetime errors on closure captures | n/a |
| test_verus_capture_is_more_precise_fail_tracked | not portable | tracked values / Send / Sync (Rust ownership & thread-safety errors) | n/a |
| test_complex_projections | not portable | Rust lifetimes and field-precise closure captures through `&Box` | n/a |
| test_complex_projections2 | not portable | Rust borrow/lifetime errors on closure captures | n/a |
| test_complex_projections3 | not portable | Rust borrow/lifetime errors on closure captures | n/a |
| test_tracked_complex_projections2 | not portable | tracked values / Send / Sync (Rust ownership & thread-safety errors) | n/a |
| test_tracked_complex_projections3 | not portable | tracked values / Send / Sync (Rust ownership & thread-safety errors) | n/a |
| fake_read_ok | not portable | `match x { _ => {} }` on a struct inside a closure (Rust fake-read semantics) | n/a |
| fake_read_ok2 | not portable | `'static` bound and `move` closure fake reads | n/a |
| return_in_loop_in_closure | ported | gap (bug): bare `return` in a nested `def` (`expression statement without effect`) | no (expect ok, got translate failure) |
| closure_local_const | ported | gap (missing): typed local `comptime Z: UInt64 = 42` inside a closure (`unsupported: typed local comptime declaration`) | no (expect ok, got translate failure) |
| closure_local_fn | ported |  | yes (expect ok, got ok) |
| closure_local_struct | not portable | a struct declared inside a closure body (Mojo has no local structs) | n/a |
| closure_edition2018 | ported | gap (missing): a closure's spec cannot mention a ghost variable of the enclosing function (`unknown name expected`; ghost vars cannot be captured) | no (expect ok, got translate failure) |
| closure_edition2021 | ported | same as closure_edition2018 | no (expect ok, got translate failure) |
| closure_verus_spec_attr_edition2018 | not portable | `#[verus_spec]` attribute syntax and `proof_decl!` | n/a |
| closure_verus_spec_attr_edition2021 | not portable | `#[verus_spec]` attribute syntax and `proof_decl!` | n/a |
| closure_edition2018_fail_tracked_var | not portable | tracked values / Send / Sync (Rust ownership & thread-safety errors) | n/a |
