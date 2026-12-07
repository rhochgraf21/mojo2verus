# modes.rs

139 cases: 13 ported (7 verdicts match today), 126 not portable.

Phase 5c (tracked tokens): a Verus `tracked struct` / tracked-only struct is a `@ghost struct T(Movable)` whose fields are ghost;
token parameters are `t: T` (`Tracked<&T>`), `mut t: T` (`Tracked<&mut T>`), `var t: T` (`Tracked<T>`, call with `t^`).
`Ghost<T>`/`Tracked<T>` wrapper values themselves have no counterpart; ghost locals are `ghost(...)`.

| case | status | reason / notes | verdict match |
|---|---|---|---|
| struct1 | not portable | spec-mode (`#[verifier::spec]`/`ghost`) fields or parameters of exec structs/functions have no Mojo counterpart (ghost fields exist only in `@ghost` tokens) | n/a |
| verus_struct1 | not portable | spec-mode (`#[verifier::spec]`/`ghost`) fields or parameters of exec structs/functions have no Mojo counterpart (ghost fields exist only in `@ghost` tokens) | n/a |
| struct_fails1 | not portable | spec-mode (`#[verifier::spec]`/`ghost`) fields or parameters of exec structs/functions have no Mojo counterpart (ghost fields exist only in `@ghost` tokens) | n/a |
| verus_struct_fails1 | not portable | spec-mode (`#[verifier::spec]`/`ghost`) fields or parameters of exec structs/functions have no Mojo counterpart (ghost fields exist only in `@ghost` tokens) | n/a |
| struct_fails1b | not portable | spec-mode (`#[verifier::spec]`/`ghost`) fields or parameters of exec structs/functions have no Mojo counterpart (ghost fields exist only in `@ghost` tokens) | n/a |
| struct_fails2 | not portable | spec-mode (`#[verifier::spec]`/`ghost`) fields or parameters of exec structs/functions have no Mojo counterpart (ghost fields exist only in `@ghost` tokens) | n/a |
| struct_fails3 | not portable | spec-mode (`#[verifier::spec]`/`ghost`) fields or parameters of exec structs/functions have no Mojo counterpart (ghost fields exist only in `@ghost` tokens) | n/a |
| struct_fails4a | not portable | spec-mode (`#[verifier::spec]`/`ghost`) fields or parameters of exec structs/functions have no Mojo counterpart (ghost fields exist only in `@ghost` tokens) | n/a |
| struct_fails4b | not portable | spec-mode (`#[verifier::spec]`/`ghost`) fields or parameters of exec structs/functions have no Mojo counterpart (ghost fields exist only in `@ghost` tokens) | n/a |
| struct_fails4c | not portable | spec-mode (`#[verifier::spec]`/`ghost`) fields or parameters of exec structs/functions have no Mojo counterpart (ghost fields exist only in `@ghost` tokens) | n/a |
| struct_fails5a | not portable | spec-mode (`#[verifier::spec]`/`ghost`) fields or parameters of exec structs/functions have no Mojo counterpart (ghost fields exist only in `@ghost` tokens) | n/a |
| struct_fails5b | not portable | spec-mode (`#[verifier::spec]`/`ghost`) fields or parameters of exec structs/functions have no Mojo counterpart (ghost fields exist only in `@ghost` tokens) | n/a |
| struct_fails5c | not portable | spec-mode (`#[verifier::spec]`/`ghost`) fields or parameters of exec structs/functions have no Mojo counterpart (ghost fields exist only in `@ghost` tokens) | n/a |
| tuple1 | not portable | `#[verifier::spec]` parameters of exec fns / spec tuples have no Mojo counterpart | n/a |
| tuple_fails1 | not portable | `#[verifier::spec]` parameters of exec fns / spec tuples have no Mojo counterpart | n/a |
| tuple_fails2 | not portable | `#[verifier::spec]` parameters of exec fns / spec tuples have no Mojo counterpart | n/a |
| tuple_fails3 | not portable | `#[verifier::spec]` parameters of exec fns / spec tuples have no Mojo counterpart | n/a |
| spec_struct_not_exec | not portable | `ghost struct`/`ghost enum` (spec-only datatypes): Mojo `@ghost` is a tracked token, constructible in exec code | n/a |
| spec_enum_not_exec | not portable | `ghost struct`/`ghost enum` (spec-only datatypes): Mojo `@ghost` is a tracked token, constructible in exec code | n/a |
| eq_mode | not portable | `#[verifier::spec]` parameters of exec fns / spec tuples have no Mojo counterpart | n/a |
| if_spec_cond | not portable | `#[verifier::spec]` parameters of exec fns / spec tuples have no Mojo counterpart | n/a |
| if_spec_cond_proof | ported | proof-fn local -> ghost local; `a + 1` -> `UInt64(a + 1)` | yes |
| regression_int_if | not portable | exec `if` on a spec local (proof-only branch) and `arbitrary()`; erasing the ghost local breaks the exec `if` | n/a |
| ret_mode | not portable | `#[verifier::returns(spec)]` exec fns | n/a |
| ret_mode_fail2 | not portable | `#[verifier::returns(spec)]` exec fns | n/a |
| ret_mode_fail_requires | not portable | exec `while` inside a `requires` block expression | n/a |
| spec_let_decl_init_fail | not portable | late-initialized `let` in a spec fn (Mojo @spec bodies are return/if/var trees; would be a translator rejection unrelated to modes) | n/a |
| let_spec_pass | ported | `#[verifier::spec] let` -> `var x = ghost(...)` | yes |
| decl_init_let_spec_fail | not portable | old-syntax `#[verifier::spec] let x: u64;` duplicate of decl_init_let_spec_fail2 | n/a |
| decl_init_let_spec_fail2 | ported | late-initialized `let ghost x` -> `var x: UInt64` + `x = ghost(...)` | no — gap: late-initialized ghost locals ("`x` is not a ghost variable") |
| decl_init_let_spec_fail3 | ported | late-initialized proof-fn local -> `var x: UInt64` + assignments | no — gap: late-initialized locals in @proof fns ("`var` in a @proof function") |
| test_field_update_fail | not portable | spec-mode (`#[verifier::spec]`/`ghost`) fields or parameters of exec structs/functions have no Mojo counterpart (ghost fields exist only in `@ghost` tokens) | n/a |
| test_mut_ref_field_fail | not portable | spec-mode (`#[verifier::spec]`/`ghost`) fields or parameters of exec structs/functions have no Mojo counterpart (ghost fields exist only in `@ghost` tokens) | n/a |
| test_mut_arg_fail1 | not portable | `#[verifier::spec]` parameters of exec fns / spec tuples have no Mojo counterpart | n/a |
| test_mut_arg_fail2 | not portable | `&mut` of an exec var passed to a proof fn inside `proof {}`: no Mojo proof-block call with a `mut` exec argument | n/a |
| test_mut_arg_fail3 | not portable | spec-mode (`#[verifier::spec]`/`ghost`) fields or parameters of exec structs/functions have no Mojo counterpart (ghost fields exist only in `@ghost` tokens) | n/a |
| test_mut_arg_fail4 | not portable | `&mut` of a ghost/tracked field of a plain struct passed to a proof fn (tracked `bool`, field-level modes) | n/a |
| test_mut_arg_fail5 | not portable | `&mut` of a ghost/tracked field of a plain struct passed to a proof fn (tracked `bool`, field-level modes) | n/a |
| test_mut_arg_fail6 | not portable | `&mut` of a ghost/tracked field of a plain struct passed to a proof fn (tracked `bool`, field-level modes) | n/a |
| test_proof_fn_call_fail | not portable | #[ignore] in Verus; also use of a moved tracked value: Mojo's own move checker rejects the port at `mojo build` | n/a |
| test_associated_proof_fn_call_pass | ported | `#[verifier::proof] struct Node` -> `@ghost struct`; `&self` proof methods; the spec-mode `other_node` param -> read token param | no — gap: `@ghost` token structs not translated yet (Phase 5c) |
| test_associated_proof_fn_call_fail_1 | not portable | Rust name-resolution error (`other_node` undefined): Mojo rejects at `mojo build` | n/a |
| test_associated_proof_fn_call_fail_2_regression_124 | not portable | use of a moved tracked value: Mojo's own move checker rejects the port at `mojo build` | n/a |
| assign_from_proof | not portable | `#[verifier::spec]` parameters of exec fns / spec tuples have no Mojo counterpart | n/a |
| tracked_double_deref | not portable | #[ignore] in Verus; `Tracked<V>` wrapper | n/a |
| ghost_wrapper_assign_fail1 | not portable | `Ghost<T>`/`Tracked<T>` wrapper values (`Ghost(..)`, `@`, `.get()`, `.borrow_mut()`) have no Mojo counterpart | n/a |
| ghost_wrapper_assign_fail2 | not portable | `Ghost<T>`/`Tracked<T>` wrapper values (`Ghost(..)`, `@`, `.get()`, `.borrow_mut()`) have no Mojo counterpart | n/a |
| ghost_wrapper_assign_fail3 | ported | `proof { e = true; }` -> `e = ghost(True)` on an exec var | yes (rejected at translate) |
| ghost_wrapper_assign_fail4 | not portable | `Ghost<T>`/`Tracked<T>` wrapper values (`Ghost(..)`, `@`, `.get()`, `.borrow_mut()`) have no Mojo counterpart | n/a |
| ghost_wrapper_call_fail1 | not portable | `Ghost<T>`/`Tracked<T>` wrapper values (`Ghost(..)`, `@`, `.get()`, `.borrow_mut()`) have no Mojo counterpart | n/a |
| ghost_wrapper_call_fail2 | not portable | `Ghost<T>`/`Tracked<T>` wrapper values (`Ghost(..)`, `@`, `.get()`, `.borrow_mut()`) have no Mojo counterpart | n/a |
| ghost_wrapper_call_fail3 | not portable | `Ghost<T>`/`Tracked<T>` wrapper values (`Ghost(..)`, `@`, `.get()`, `.borrow_mut()`) have no Mojo counterpart | n/a |
| ghost_wrapper_call_mut_fail1 | not portable | `Ghost<T>`/`Tracked<T>` wrapper values (`Ghost(..)`, `@`, `.get()`, `.borrow_mut()`) have no Mojo counterpart | n/a |
| ghost_wrapper_call_mut_fail2 | not portable | `Ghost<T>`/`Tracked<T>` wrapper values (`Ghost(..)`, `@`, `.get()`, `.borrow_mut()`) have no Mojo counterpart | n/a |
| ghost_wrapper_call_mut_fail3 | not portable | `Ghost<T>`/`Tracked<T>` wrapper values (`Ghost(..)`, `@`, `.get()`, `.borrow_mut()`) have no Mojo counterpart | n/a |
| ghost_wrapper_call_mut_fail4 | not portable | `Ghost<T>`/`Tracked<T>` wrapper values (`Ghost(..)`, `@`, `.get()`, `.borrow_mut()`) have no Mojo counterpart | n/a |
| ghost_wrapper_assign_struct_fail1 | not portable | `Ghost<T>`/`Tracked<T>` wrapper values (`Ghost(..)`, `@`, `.get()`, `.borrow_mut()`) have no Mojo counterpart | n/a |
| ghost_wrapper_assign_struct_fail2 | not portable | `Ghost<T>`/`Tracked<T>` wrapper values (`Ghost(..)`, `@`, `.get()`, `.borrow_mut()`) have no Mojo counterpart | n/a |
| ghost_wrapper_assign_struct_fail3 | not portable | `Ghost<T>`/`Tracked<T>` wrapper values (`Ghost(..)`, `@`, `.get()`, `.borrow_mut()`) have no Mojo counterpart | n/a |
| tracked_ghost_typ_params_make | not portable | generic structs holding `Tracked<Tok>`/`Ghost<Tok>`; token fields of tokens (m2v tokens have ghost fields only) | n/a |
| tracked_tracked_typ_params_misc | not portable | generic structs holding `Tracked<Tok>`/`Ghost<Tok>`; token fields of tokens (m2v tokens have ghost fields only) | n/a |
| tracked_ghost_typ_params_misc | not portable | generic structs holding `Tracked<Tok>`/`Ghost<Tok>`; token fields of tokens (m2v tokens have ghost fields only) | n/a |
| test_or_pattern_mode_inconsistent | not portable | or-patterns over enum fields with per-field modes | n/a |
| test_or_pattern_mode_inconsistent2 | not portable | or-patterns over enum fields with per-field modes | n/a |
| test_struct_pattern_fields_out_of_order_fail_issue_348 | not portable | tracked fields inside tracked structs / destructuring or `..` update of tokens (m2v tokens have ghost fields only; no token destructuring) | n/a |
| test_struct_pattern_fields_out_of_order_success_issue_348 | not portable | tracked fields inside tracked structs / destructuring or `..` update of tokens (m2v tokens have ghost fields only; no token destructuring) | n/a |
| test_struct_pattern_fields_numeric_out_of_order_fail | not portable | tracked fields inside tracked structs / destructuring or `..` update of tokens (m2v tokens have ghost fields only; no token destructuring) | n/a |
| test_use_exec_var_in_forall | not portable | `assert forall ... by { if .. }` with a branching proof block; not a mode feature with a Mojo counterpart (mode of exec var in forall body) | n/a |
| initialize_proof_var_in_exec | not portable | `let tracked b = false`: tracked locals of non-token types have no Mojo counterpart | n/a |
| initialize_spec_var_in_exec | ported | `let ghost b = false` -> `var b = ghost(False)` | yes |
| assign_proof_var_in_exec | not portable | `let tracked b = false`: tracked locals of non-token types have no Mojo counterpart | n/a |
| assign_spec_var_in_exec | not portable | `let ghost b; b = false;` (exec assignment of a ghost local): a Mojo exec assignment is just an exec var, and `ghost(...)` would be the correct form | n/a |
| declare_proof_var_in_exec | not portable | `let tracked b = false`: tracked locals of non-token types have no Mojo counterpart | n/a |
| declare_spec_var_in_exec | ported | `let ghost mut b; proof { b = false; }` -> `var b: Bool` + `b = ghost(False)` | no — gap: late-initialized ghost locals |
| ghost_decl_enters_ghost_code | not portable | `Ghost<T>`/`Tracked<T>` wrapper values (`Ghost(..)`, `@`, `.get()`, `.borrow_mut()`) have no Mojo counterpart | n/a |
| temp_vars_are_hygienic1 | not portable | `Ghost<T>`/`Tracked<T>` wrapper values (`Ghost(..)`, `@`, `.get()`, `.borrow_mut()`) have no Mojo counterpart | n/a |
| temp_vars_are_hygienic2 | not portable | `Ghost<T>`/`Tracked<T>` wrapper values (`Ghost(..)`, `@`, `.get()`, `.borrow_mut()`) have no Mojo counterpart | n/a |
| fn_param_wrappers | not portable | `Ghost<T>`/`Tracked<T>` wrapper values (`Ghost(..)`, `@`, `.get()`, `.borrow_mut()`) have no Mojo counterpart (`Ghost<int>` parameters) | n/a |
| fn_param_wrappers_mut_no_modify_ghost | not portable | `Ghost<T>`/`Tracked<T>` wrapper values (`Ghost(..)`, `@`, `.get()`, `.borrow_mut()`) have no Mojo counterpart | n/a |
| fn_param_wrappers_mut | ported | `struct S(int)` -> `@ghost struct S(Movable)` with ghost field `v`; `Tracked<&mut S>` -> `mut t: S`, `Tracked<S>` -> `var t: S`, `let tracked mut t2 = t1` -> `var t2 = t1^`; `*final(t) == *old(t)` -> `t.v == old(t).v` | no — gap: `@ghost` token structs not translated yet (Phase 5c) |
| fn_param_wrappers_mut_fail1 | not portable | `Ghost<T>`/`Tracked<T>` wrapper values (`Ghost(..)`, `@`, `.get()`, `.borrow_mut()`) have no Mojo counterpart | n/a |
| fn_param_wrappers_mut_fail2 | not portable | `Ghost<T>`/`Tracked<T>` wrapper values (`Ghost(..)`, `@`, `.get()`, `.borrow_mut()`) have no Mojo counterpart | n/a |
| fn_param_wrappers_mut_fail3 | not portable | `Ghost<T>`/`Tracked<T>` wrapper values (`Ghost(..)`, `@`, `.get()`, `.borrow_mut()`) have no Mojo counterpart | n/a |
| fn_param_wrappers_mut_well_formed1 | not portable | `Ghost<T>`/`Tracked<T>` wrapper values (`Ghost(..)`, `@`, `.get()`, `.borrow_mut()`) have no Mojo counterpart | n/a |
| fn_param_wrappers_mut_ill_formed2 | not portable | `Ghost<T>`/`Tracked<T>` wrapper values (`Ghost(..)`, `@`, `.get()`, `.borrow_mut()`) have no Mojo counterpart | n/a |
| fn_param_wrappers_mut_wrong_mode1 | not portable | `Ghost<T>`/`Tracked<T>` wrapper values (`Ghost(..)`, `@`, `.get()`, `.borrow_mut()`) have no Mojo counterpart | n/a |
| fn_param_wrappers_mut_wrong_mode2 | not portable | `Ghost<T>`/`Tracked<T>` wrapper values (`Ghost(..)`, `@`, `.get()`, `.borrow_mut()`) have no Mojo counterpart (`Ghost(&mut t)` coerces a token borrow to spec) | n/a |
| ghost_tracked_new1 | not portable | `Ghost<T>`/`Tracked<T>` wrapper values (`Ghost(..)`, `@`, `.get()`, `.borrow_mut()`) have no Mojo counterpart | n/a |
| ghost_tracked_new_fail1 | not portable | `Ghost<T>`/`Tracked<T>` wrapper values (`Ghost(..)`, `@`, `.get()`, `.borrow_mut()`) have no Mojo counterpart | n/a |
| ghost_tracked_new_fail2 | not portable | `Ghost<T>`/`Tracked<T>` wrapper values (`Ghost(..)`, `@`, `.get()`, `.borrow_mut()`) have no Mojo counterpart | n/a |
| ghost_tracked_new_fail3 | not portable | use of a moved tracked value: Mojo's own move checker rejects the port at `mojo build` | n/a |
| ghost_tracked_new_fail4 | not portable | use of a moved tracked value: Mojo's own move checker rejects the port at `mojo build` | n/a |
| ghost_tracked_new_fail5 | not portable | `Ghost<T>`/`Tracked<T>` wrapper values (`Ghost(..)`, `@`, `.get()`, `.borrow_mut()`) have no Mojo counterpart | n/a |
| let_tracked_wildcard_in_exec | ported | empty `@ghost struct X`; `proof fn stuff() -> tracked X` -> exec `def stuff() -> X` (`@proof` fns are erased, so exec code cannot call one for a token); `let tracked _ =` -> `_ =` | yes (an empty @ghost struct is accepted as a plain struct today) |
| destructure_tracked_shorthand | not portable | tracked fields inside tracked structs / destructuring or `..` update of tokens (m2v tokens have ghost fields only; no token destructuring) | n/a |
| destructure_ghost_shorthand | not portable | tracked fields inside tracked structs / destructuring or `..` update of tokens (m2v tokens have ghost fields only; no token destructuring) | n/a |
| new_ghost_wrapper_is_tracked | not portable | `Ghost<T>`/`Tracked<T>` wrapper values (`Ghost(..)`, `@`, `.get()`, `.borrow_mut()`) have no Mojo counterpart | n/a |
| ghost_wrapper_is_copyable | not portable | `Ghost<T>`/`Tracked<T>` wrapper values (`Ghost(..)`, `@`, `.get()`, `.borrow_mut()`) have no Mojo counterpart | n/a |
| old_in_exec_mode_issue922 | not portable | `old(x)` in exec code: `old` is erased only in spec positions, so `mojo build` rejects the unknown name first | n/a |
| match_tracked_ghost_field | not portable | tracked fields inside tracked structs / destructuring or `..` update of tokens (m2v tokens have ghost fields only; no token destructuring) | n/a |
| empty_tuple_ghost | not portable | `Ghost<T>`/`Tracked<T>` wrapper values (`Ghost(..)`, `@`, `.get()`, `.borrow_mut()`) have no Mojo counterpart | n/a |
| old_is_spec_issue963 | ported | `tracked m: &X` / `&mut X` -> `m: X` / `mut m: X`; `g(&*old(m))` -> `g(old(m))` | yes (rejected at translate, but only because `@ghost` is unsupported; recheck after Phase 5c) |
| axiom_with_body | not portable | `axiom fn` has no Mojo counterpart | n/a |
| nonaxiom_without_body | not portable | bodiless proof fn (Rust `;` body) has no Mojo counterpart | n/a |
| loop_decreases_clause_spec_check | ported | `loop decreases foo()` -> `while True: decreases(foo())` | no — automatic spec version of the pure exec fn `foo` is accepted in `decreases` (cf. KNOWN_DIFFERENCES "automatic spec versions"); the loop then fails its decreases check |
| fine_grained_checking_for_ctor_with_update | not portable | tracked fields inside tracked structs / destructuring or `..` update of tokens (m2v tokens have ghost fields only; no token destructuring) | n/a |
| fine_grained_checking_for_ctor_with_update2 | not portable | tracked fields inside tracked structs / destructuring or `..` update of tokens (m2v tokens have ghost fields only; no token destructuring) | n/a |
| tracked_ctor_immediately_coerce_to_spec | not portable | `Ghost<T>`/`Tracked<T>` wrapper values (`Ghost(..)`, `@`, `.get()`, `.borrow_mut()`) have no Mojo counterpart | n/a |
| tracked_ctor_in_spec_fn | not portable | `Ghost<T>`/`Tracked<T>` wrapper values (`Ghost(..)`, `@`, `.get()`, `.borrow_mut()`) have no Mojo counterpart | n/a |
| tracked_ctor_spec_value_cannot_be_promoted_to_tracked | not portable | `Ghost<T>`/`Tracked<T>` wrapper values (`Ghost(..)`, `@`, `.get()`, `.borrow_mut()`) have no Mojo counterpart | n/a |
| tracked_ctor_tracked_value_remains_tracked | not portable | `Ghost<T>`/`Tracked<T>` wrapper values (`Ghost(..)`, `@`, `.get()`, `.borrow_mut()`) have no Mojo counterpart | n/a |
| tracked_ctor_consumes_tracked_value | not portable | use of a moved tracked value: Mojo's own move checker rejects the port at `mojo build` | n/a |
| tracked_ctor_coerced_to_spec_does_not_consume | not portable | `Ghost<T>`/`Tracked<T>` wrapper values (`Ghost(..)`, `@`, `.get()`, `.borrow_mut()`) have no Mojo counterpart | n/a |
| tracked_ctor_immediately_coerce_to_spec_fail | not portable | `Ghost<T>`/`Tracked<T>` wrapper values (`Ghost(..)`, `@`, `.get()`, `.borrow_mut()`) have no Mojo counterpart | n/a |
| tracked_tracked_get | not portable | `Ghost<T>`/`Tracked<T>` wrapper values (`Ghost(..)`, `@`, `.get()`, `.borrow_mut()`) have no Mojo counterpart | n/a |
| ghost_tracked_get | not portable | `Ghost<T>`/`Tracked<T>` wrapper values (`Ghost(..)`, `@`, `.get()`, `.borrow_mut()`) have no Mojo counterpart | n/a |
| ghost_tracked_borrow | not portable | `Ghost<T>`/`Tracked<T>` wrapper values (`Ghost(..)`, `@`, `.get()`, `.borrow_mut()`) have no Mojo counterpart | n/a |
| tracked_ghost_get | not portable | `Ghost<T>`/`Tracked<T>` wrapper values (`Ghost(..)`, `@`, `.get()`, `.borrow_mut()`) have no Mojo counterpart | n/a |
| tracked_var_consumed_in_tuple_in_match_scrutinee | not portable | use of a moved tracked value: Mojo's own move checker rejects the port at `mojo build` | n/a |
| ghost_tracked_explicit_type_args | not portable | `Ghost<T>`/`Tracked<T>` wrapper values (`Ghost(..)`, `@`, `.get()`, `.borrow_mut()`) have no Mojo counterpart | n/a |
| ghost_explicit_type_arg_in_spec | not portable | `Ghost<T>`/`Tracked<T>` wrapper values (`Ghost(..)`, `@`, `.get()`, `.borrow_mut()`) have no Mojo counterpart | n/a |
| ghost_explicit_type_arg_mismatch | not portable | `Ghost<T>`/`Tracked<T>` wrapper values (`Ghost(..)`, `@`, `.get()`, `.borrow_mut()`) have no Mojo counterpart | n/a |
| match_in_pure_expr | not portable | not a mode test (match in requires/assert over a custom Option enum); covered by match.rs | n/a |
| mode_checking_in_return_stmt_with_unit_return | ported | spec fn returning a token passed to a `var` token param of a proof fn | yes (rejected at translate, but only because `@ghost` is unsupported; recheck after Phase 5c) |
| builtin_add_fail_issue2703 | not portable | Verus builtins `add`/`spec_neg` named in exec code | n/a |
| builtin_spec_neg_fail_issue2703 | not portable | Verus builtins `add`/`spec_neg` named in exec code | n/a |
| exec_attr_proof_fn_issue3147 | not portable | conflicting/repeated Verus mode attributes (`#[verifier::exec]` + `proof fn`) | n/a |
| exec_attr_private_proof_method_issue3147 | not portable | conflicting/repeated Verus mode attributes (`#[verifier::exec]` + `proof fn`) | n/a |
| proof_exec_attrs_issue3147 | not portable | conflicting/repeated Verus mode attributes (`#[verifier::exec]` + `proof fn`) | n/a |
| exec_attr_checked_spec_fn_issue3147 | not portable | conflicting/repeated Verus mode attributes (`#[verifier::exec]` + `proof fn`) | n/a |
| repeated_mode_attrs_issue3147 | not portable | conflicting/repeated Verus mode attributes (`#[verifier::exec]` + `proof fn`) | n/a |
| break_from_proof_block_issue3171 | not portable | `break`/`continue` inside a `proof {}` block / ghost initializer: no Mojo proof block containing statements | n/a |
| break_with_value_from_proof_block_issue3171 | not portable | `break`/`continue` inside a `proof {}` block / ghost initializer: no Mojo proof block containing statements | n/a |
| continue_from_proof_block_issue3171 | not portable | `break`/`continue` inside a `proof {}` block / ghost initializer: no Mojo proof block containing statements | n/a |
| break_from_tracked_issue3171 | not portable | `Ghost<T>`/`Tracked<T>` wrapper values (`Ghost(..)`, `@`, `.get()`, `.borrow_mut()`) have no Mojo counterpart | n/a |
| break_from_ghost_issue3171 | not portable | `Ghost<T>`/`Tracked<T>` wrapper values (`Ghost(..)`, `@`, `.get()`, `.borrow_mut()`) have no Mojo counterpart | n/a |
| break_from_ghost_local_issue3171 | not portable | `break`/`continue` inside a `proof {}` block / ghost initializer: no Mojo proof block containing statements | n/a |
| exec_match_on_ghost1 | not portable | spec-mode (`#[verifier::spec]`/`ghost`) fields or parameters of exec structs/functions have no Mojo counterpart (ghost fields exist only in `@ghost` tokens) | n/a |
| exec_match_on_ghost2 | not portable | spec-mode (`#[verifier::spec]`/`ghost`) fields or parameters of exec structs/functions have no Mojo counterpart (ghost fields exist only in `@ghost` tokens) | n/a |
