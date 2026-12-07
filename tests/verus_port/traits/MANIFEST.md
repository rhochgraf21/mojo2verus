# traits.rs

225 cases: 36 ported, 189 not portable; 12/36 ported verdicts match Verus.

| case | status | reason / notes | verdict match |
|---|---|---|---|
| supported_1 | ported |  | yes (expect ok, got ok) |
| test_supported_2 | not portable | trait type parameters (Mojo 1.2 traits take no parameters) | n/a |
| test_unsupported_2 | not portable | trait-bound cyclic self-reference detection | n/a |
| test_supported_3 | ported |  | yes (expect ok, got ok) |
| test_supported_7 | not portable | struct field of closure type `F: Fn(bool) -> bool` | n/a |
| test_supported_8 | not portable | trait type parameters with two impls for one struct | n/a |
| test_supported_9 | not portable | trait type parameters (two impls of `T<A>` for one struct) | n/a |
| test_supported_12 | not portable | method with a `where S: SomeTrait` bound on the impl's type parameter (conditional method) | n/a |
| test_ill_formed_1 | not portable | Verus trait-spec syntax well-formedness error (no_method_body / VERUS_SPEC) | n/a |
| test_ill_formed_2 | not portable | Verus trait-spec syntax well-formedness error (no_method_body / VERUS_SPEC) | n/a |
| test_ill_formed_3 | not portable | Verus trait-spec syntax well-formedness error (no_method_body / VERUS_SPEC) | n/a |
| test_ill_formed_4 | not portable | Verus trait-spec syntax well-formedness error (no_method_body / VERUS_SPEC) | n/a |
| test_ill_formed_5 | not portable | Verus trait-spec syntax well-formedness error (no_method_body / VERUS_SPEC) | n/a |
| test_ill_formed_6 | not portable | Verus trait-spec syntax well-formedness error (no_method_body / VERUS_SPEC) | n/a |
| test_ill_formed_7 | not portable | Verus trait-spec syntax well-formedness error (no_method_body / VERUS_SPEC) | n/a |
| test_ill_formed_8 | ported | gap (missing): implementations may add `@requires` (the translator then drops the trait's requires) instead of being rejected | no (expect reject, got ok) |
| test_ill_formed_10 | not portable | Verus trait-spec syntax well-formedness error (no_method_body / VERUS_SPEC) | n/a |
| test_ill_formed_11 | not portable | Verus trait-spec syntax well-formedness error (no_method_body / VERUS_SPEC) | n/a |
| test_ill_formed_12 | not portable | Verus trait-spec syntax well-formedness error (no_method_body / VERUS_SPEC) | n/a |
| test_ill_formed_13 | not portable | Verus trait-spec syntax well-formedness error (no_method_body / VERUS_SPEC) | n/a |
| test_ill_formed_14 | not portable | Verus trait-spec syntax well-formedness error (no_method_body / VERUS_SPEC) | n/a |
| test_ill_formed_15_todo | not portable | Verus trait-spec syntax well-formedness error (no_method_body / VERUS_SPEC) | n/a |
| test_ill_formed_16 | not portable | Verus trait-spec syntax well-formedness error (no_method_body / VERUS_SPEC) | n/a |
| test_mode_matches_1 | not portable | spec/proof/exec mode matching (Verus modes) | n/a |
| test_mode_matches_2 | not portable | spec/proof/exec mode matching (Verus modes) | n/a |
| test_mode_matches_3 | not portable | spec/proof/exec mode matching (Verus modes) | n/a |
| test_mode_matches_4 | not portable | spec/proof/exec mode matching (Verus modes) | n/a |
| test_mode_matches_5 | not portable | spec/proof/exec mode matching (Verus modes) | n/a |
| test_mode_matches_6 | not portable | spec/proof/exec mode matching (Verus modes) | n/a |
| test_mode_matches_7 | not portable | spec/proof/exec mode matching (Verus modes) | n/a |
| test_mode_matches_8 | not portable | spec/proof/exec mode matching (Verus modes) | n/a |
| test_termination_1 | not portable | trait/impl termination cycle detection through trait bounds/impls (Verus encoding) | n/a |
| test_termination_1b | not portable | trait/impl termination cycle detection through trait bounds/impls (Verus encoding) | n/a |
| test_termination_2 | not portable | trait/impl termination cycle detection through trait bounds/impls (Verus encoding) | n/a |
| test_termination_3 | ported | verdict matches only because of the empty-body erasure bug | yes (expect reject, got rejected at mojo) |
| test_termination_4_ok | ported |  | yes (expect ok, got ok) |
| test_termination_4_fail_1a | ported | gap (count): Verus reports the decreases and the `n - 1` underflow failures; under mojo2verus Verus stops after the first error in the function ("not all errors may have been reported") | no (expect fail 2, got fail 1) |
| test_termination_4_fail_1b | ported |  | yes (expect fail 1, got fail 1) |
| test_termination_4_fail_1c | ported | `g` without decreases as `@partial`; `0 < n` as `n > 0` (Mojo literal comparison); same error-count difference as test_termination_4_fail_1a (1 of 2 reported) | no (expect fail 2, got fail 1) |
| test_termination_4_fail_2a | ported | same error-count difference as test_termination_4_fail_1a | no (expect fail 2, got fail 1) |
| test_termination_4_fail_2b | ported |  | yes (expect fail 1, got fail 1) |
| test_termination_5_fail_1 | not portable | trait/impl termination cycle detection through trait bounds/impls (Verus encoding) | n/a |
| test_termination_5_fail_2 | not portable | trait/impl termination cycle detection through trait bounds/impls (Verus encoding) | n/a |
| test_termination_5_fail_3 | not portable | trait/impl termination cycle detection through trait bounds/impls (Verus encoding) | n/a |
| test_termination_5_fail_4 | not portable | trait/impl termination cycle detection through trait bounds/impls (Verus encoding) | n/a |
| test_termination_5_fail_5 | not portable | trait/impl termination cycle detection through trait bounds/impls (Verus encoding) | n/a |
| test_termination_5_fail_6 | not portable | trait/impl termination cycle detection through trait bounds/impls (Verus encoding) | n/a |
| test_termination_5_fail_7 | not portable | trait/impl termination cycle detection through trait bounds/impls (Verus encoding) | n/a |
| test_termination_5_fail_8 | not portable | trait/impl termination cycle detection through trait bounds/impls (Verus encoding) | n/a |
| test_termination_5_fail_9 | not portable | trait/impl termination cycle detection through trait bounds/impls (Verus encoding) | n/a |
| test_termination_5_fail_10 | not portable | trait/impl termination cycle detection through trait bounds/impls (Verus encoding) | n/a |
| test_termination_6 | not portable | `reveal_with_fuel` (no DSL counterpart) and `impl T for bool/u8` | n/a |
| test_termination_bounds_1 | not portable | trait/impl termination cycle detection through trait bounds/impls (Verus encoding) | n/a |
| test_termination_bounds_1b | not portable | trait/impl termination cycle detection through trait bounds/impls (Verus encoding) | n/a |
| test_termination_bounds_2 | not portable | trait/impl termination cycle detection through trait bounds/impls (Verus encoding) | n/a |
| test_termination_bounds_3 | not portable | trait/impl termination cycle detection through trait bounds/impls (Verus encoding) | n/a |
| test_termination_bounds_unsupported_0 | not portable | trait/impl termination cycle detection through trait bounds/impls (Verus encoding) | n/a |
| test_termination_4_bounds_supported_1 | not portable | trait/impl termination checking through impl bounds / tuple Clone (Verus encoding) | n/a |
| test_termination_4_bounds_supported_2 | not portable | trait-bound termination through impl bounds | n/a |
| test_termination_tuple_clone | not portable | `Clone` impls on tuples in termination checking | n/a |
| test_termination_tuple_clone_fail | not portable | trait/impl termination checking through impl bounds / tuple Clone (Verus encoding) | n/a |
| test_termination_assoc_bounds_fail_1 | not portable | trait/impl termination cycle detection through trait bounds/impls (Verus encoding) | n/a |
| test_termination_assoc_bounds_fail_2 | not portable | trait/impl termination cycle detection through trait bounds/impls (Verus encoding) | n/a |
| test_termination_assoc_bounds_proof_cycle | not portable | trait/impl termination cycle detection through trait bounds/impls (Verus encoding) | n/a |
| test_termination_assoc_bounds_generic_spec_cycle | not portable | trait/impl termination cycle detection through trait bounds/impls (Verus encoding) | n/a |
| test_assoc_bounds_2_pass | not portable | associated types with bounds | n/a |
| test_assoc_bounds_regression_955 | not portable | associated types with bounds | n/a |
| test_termination_assoc_bounds_fail_3 | not portable | trait/impl termination cycle detection through trait bounds/impls (Verus encoding) | n/a |
| test_assoc_bounds_4_pass | not portable | associated types with bounds | n/a |
| test_assoc_bounds_holes | not portable | associated types with bounds | n/a |
| test_assoc_bounds_holes_default_method | not portable | associated types with bounds | n/a |
| test_assoc_bounds_holes_method_generics | not portable | associated types with bounds | n/a |
| test_verify_1 | ported |  | yes (expect fail 1, got fail 1) |
| test_verify_2 | ported |  | yes (expect fail 1, got fail 1) |
| test_verify_3 | ported | gap (bug): a `@spec` method taking `self` is called as `S::req((*self))` against `&self` (rustc E0308) | no (expect fail 1, got verus failure) |
| test_verify_3_not_named_self | ported |  | yes (expect fail 1, got fail 1) |
| test_verify_4 | ported | gap (bug): a `@spec` method taking `self` is called as `S::req((*self))` against `&self` (rustc E0308) | no (expect fail 1, got verus failure) |
| test_verify_5 | ported | gap (bug): a `@spec` method taking `self` is called as `S::req((*self))` against `&self` (rustc E0308); gap (design): generic functions are verified only per instantiation; an uninstantiated generic body is never checked | no (expect fail 1, got verus failure) |
| test_verify_6 | not portable | trait type parameter `T<A>` | n/a |
| test_verify_6_no_self | not portable | trait type parameter `T<A>` | n/a |
| test_verify_loop | not portable | `<A as T>::f()` on an uninstantiated generic in a spec fn type argument `g::<A>` with `decreases`; exec_allows_no_decreases_clause on a non-terminating loop | n/a |
| test_multiple | ported | gap (design): generic functions are verified only per instantiation; an uninstantiated generic body is never checked | no (expect fail 1, got ok) |
| test_generic_1_ok | not portable | trait type parameter `T<A>` with tuple instantiation | n/a |
| test_generic_1_ok_markers | not portable | trait type parameter and `Sized` markers | n/a |
| test_generic_1_fail | not portable | trait type parameter `T<A>` | n/a |
| test_generic_2 | not portable | trait type parameter `T<A>` | n/a |
| test_generic_3 | ported | gap (bug): a `@spec` method taking `self` is called as `S::req((*self))` against `&self` (rustc E0308); `S<bool, bool>` as a two-Bool struct | no (expect fail 2, got verus failure) |
| test_generic_4 | not portable | trait type parameters `T<A0, A1: U1>` | n/a |
| test_self_ok | not portable | methods returning `&'a Self` (Rust references with lifetimes) | n/a |
| test_self_fail | not portable | methods returning `&'a Self` (Rust references with lifetimes) | n/a |
| test_ok_where_clause | ported | gap (bug): erasing `@spec`/`@proof` methods leaves an empty trait/struct body, so `mojo build` fails | no (expect ok, got mojo failure) |
| test_bounds_axioms | not portable | blanket impl `impl<C: T> T for S<C>` and trait-bound axioms | n/a |
| test_broadcast_forall1 | not portable | `broadcast proof fn` | n/a |
| test_broadcast_forall2 | not portable | `broadcast proof fn` | n/a |
| test_broadcast_forall_causes_cycle | not portable | `broadcast proof fn` | n/a |
| test_broadcast_forall_causes_cycle_simple | not portable | `broadcast proof fn` | n/a |
| test_decreases_trait_bound_unsound | not portable | inline AIR statements | n/a |
| test_decreases_trait_bound_sound | not portable | inline AIR / trait-bound decreases encoding | n/a |
| test_synthetic_type_params | not portable | uninterpreted generic spec fn `global_type_id::<A>()` and `impl Trait` argument type params | n/a |
| test_explicit_return_stmt | not portable | trait type parameter `Tr<T>` | n/a |
| issue311_overlapping_names_ensures | not portable | trait type parameter `Tr<T>` | n/a |
| issue311_overlapping_names_requires | not portable | trait type parameter `Tr<T>` | n/a |
| test_impl_trait_bound | not portable | `impl Trait` in argument position with trait-bound cycles | n/a |
| test_impl_trait_bound_cycle | not portable | `impl Trait` bound cycle detection | n/a |
| test_impl_trait_bound_cycle1 | not portable | `impl Trait` bound cycle detection | n/a |
| test_impl_trait_bound_cycle2 | not portable | `impl Trait` bound cycle detection | n/a |
| test_impl_trait_bound_cycle3 | not portable | `impl Trait` bound cycle detection | n/a |
| test_impl_trait_bound_cycle4 | not portable | trait-bound termination cycle through `impl Trait` | n/a |
| test_impl_trait_req_ens_graph_edge | not portable | trait-impl dependency graph edge test | n/a |
| trait_fn_with_0_params | ported | gap (bug): spec twin of a static method is referenced without `Self::` (`m2v_spec_<f>` not found); test3/test6 generic (gap (design): generic functions are verified only per instantiation; an uninstantiated generic body is never checked) | no (expect fail 4, got verus failure) |
| trait_req_ens_poly | not portable | `forall\|k: Self\|` quantifier over a trait's Self type (spec binders are Int only) | n/a |
| trait_implement_all_trait_items | not portable | Rust error: missing trait items (Mojo has its own conformance check, but the case tests rustc) | n/a |
| proof_fn_spec_self | ported | gap (bug): erasing `@spec`/`@proof` methods leaves an empty trait/struct body, so `mojo build` fails | no (expect fail 1, got mojo failure) |
| proof_fn_spec_self_with_proof_arg | not portable | Rust move error on tracked proof arguments | n/a |
| test_specialize_self_types | not portable | Rust impl specialization / dispatch by bounds | n/a |
| test_specialize_self_types_fail | not portable | Rust impl specialization / dispatch by bounds (Copy, Sized, Send, Sync, Unpin, tuples) | n/a |
| test_specialize1 | not portable | Rust impl specialization / dispatch by bounds (Copy, Sized, Send, Sync, Unpin, tuples) | n/a |
| test_specialize1_fails | not portable | Rust impl specialization / dispatch by bounds (Copy, Sized, Send, Sync, Unpin, tuples) | n/a |
| test_specialize2 | not portable | Rust impl specialization / dispatch by bounds (Copy, Sized, Send, Sync, Unpin, tuples) | n/a |
| test_specialize2_fails | not portable | Rust impl specialization / dispatch by bounds (Copy, Sized, Send, Sync, Unpin, tuples) | n/a |
| test_specialize2_decorated_fails | not portable | Rust impl specialization / dispatch by bounds (Copy, Sized, Send, Sync, Unpin, tuples) | n/a |
| test_specialize3 | not portable | Rust impl specialization / dispatch by bounds (Copy, Sized, Send, Sync, Unpin, tuples) | n/a |
| test_specialize3_fails | not portable | Rust impl specialization / dispatch by bounds (Copy, Sized, Send, Sync, Unpin, tuples) | n/a |
| test_specialize4 | not portable | Rust impl specialization / dispatch by bounds (Copy, Sized, Send, Sync, Unpin, tuples) | n/a |
| test_specialize4_fails | not portable | Rust impl specialization / dispatch by bounds (Copy, Sized, Send, Sync, Unpin, tuples) | n/a |
| test_specialize4_decorated_fails | not portable | Rust impl specialization / dispatch by bounds (Copy, Sized, Send, Sync, Unpin, tuples) | n/a |
| test_specialize_dispatch_by_bound | not portable | Rust impl specialization / dispatch by bounds (Copy, Sized, Send, Sync, Unpin, tuples) | n/a |
| test_specialize_dispatch_by_bound_copy | not portable | Rust impl specialization / dispatch by bounds (Copy, Sized, Send, Sync, Unpin, tuples) | n/a |
| test_specialize_dispatch_by_bound_tuple | not portable | Rust impl specialization / dispatch by bounds (Copy, Sized, Send, Sync, Unpin, tuples) | n/a |
| test_specialize_dispatch_by_bound_sized | not portable | Rust impl specialization / dispatch by bounds (Copy, Sized, Send, Sync, Unpin, tuples) | n/a |
| test_specialize_dispatch_by_bound_send | not portable | Rust impl specialization / dispatch by bounds (Copy, Sized, Send, Sync, Unpin, tuples) | n/a |
| test_specialize_dispatch_by_bound_sync | not portable | Rust impl specialization / dispatch by bounds (Copy, Sized, Send, Sync, Unpin, tuples) | n/a |
| test_specialize_dispatch_by_bound_unpin | not portable | Rust impl specialization / dispatch by bounds (Copy, Sized, Send, Sync, Unpin, tuples) | n/a |
| test_tuples_and_marker_traits | not portable | Rust marker traits on tuples | n/a |
| test_conflicting_sizedness_constraints | not portable | Rust sizedness constraints | n/a |
| test_specialize_dispatch_copy_clone_ok | not portable | Rust specialization / dispatch by Copy/Clone bounds | n/a |
| test_specialize_dispatch_by_bound_defaults | not portable | Rust impl specialization / dispatch by bounds (Copy, Sized, Send, Sync, Unpin, tuples) | n/a |
| test_trait_inline | not portable | `#[verifier::inline]` and trait type parameter | n/a |
| test_trait_inline_fails | not portable | `#[verifier::inline]` and trait type parameter | n/a |
| test_trait_inline2 | not portable | `#[verifier::inline]`, trait type parameter, uninterp generic spec fn | n/a |
| recommends_in_ensures_issue370 | ported | gap (bug): a `@spec` method taking `self` is called as `S::req((*self))` against `&self` (rustc E0308) | no (expect fail 1, got verus failure) |
| trait_fn_opaqueness | not portable | `#[verifier::opaque]` placement rule on trait fns | n/a |
| disallow_drop_with_requires | not portable | Rust `Drop` impl rules (opens_invariants / no_unwind) | n/a |
| allow_drop_without_requires_and_opens_invariants_none | not portable | Rust `Drop` impl with `opens_invariants` | n/a |
| disallow_external_drop | not portable | Rust `Drop` impl rules (opens_invariants / no_unwind) | n/a |
| allow_external_body_drop | not portable | `external_body` Drop impl | n/a |
| disallow_external_body_drop_with_requires | not portable | Rust `Drop` impl rules (opens_invariants / no_unwind) | n/a |
| diallow_open_invariants_on_drop | not portable | Rust `Drop` impl rules (opens_invariants / no_unwind) | n/a |
| diallow_unwind_on_drop | not portable | Rust `Drop` impl rules (opens_invariants / no_unwind) | n/a |
| allow_unwrapping_syntax_for_trait_exec_decls | not portable | Verus `Tracked(..)`/`Ghost(..)` unwrapping parameter syntax | n/a |
| trait_argument_names_issue278_1 | ported | gap (bug): inherited trait specs keep the trait's parameter names (`unknown name a` when the impl renames `a` to `b`) | no (expect ok, got translate failure) |
| trait_argument_names_issue278_2 | ported | same parameter-renaming bug as issue278_1 | no (expect ok, got translate failure) |
| trait_argument_names_issue278_3 | ported | same parameter-renaming bug as issue278_1 | no (expect fail 1, got translate failure) |
| impl_of_non_private_trait_fn_must_be_open_or_closed_1_regression_382 | not portable | `open`/`closed` spec visibility rules | n/a |
| impl_of_non_private_trait_fn_must_be_open_or_closed_2_regression_382 | not portable | `open`/`closed` spec visibility rules | n/a |
| disallow_open_on_trait_fn_decl | not portable | `open`/`closed` spec visibility rules | n/a |
| require_open_closed_on_pub_crate | not portable | `open`/`closed` spec visibility rules | n/a |
| trait_return_unit | not portable | trait type parameters (`E<V>`, `View<V>` with `()` instantiations) | n/a |
| termination_fail_issue784 | not portable | trait/impl termination cycle detection | n/a |
| termination_fail_issue784_bigger_impl_chain | not portable | trait/impl termination cycle detection | n/a |
| trait_bound_query | not portable | trait-bound queries on associated types | n/a |
| trait_bound_delayed | not portable | `broadcast proof fn` and external_body | n/a |
| trait_impl_bound_regression_833_0 | not portable | associated types with trait bounds | n/a |
| trait_assoc_type_bound | not portable | associated types with trait bounds | n/a |
| trait_impl_bound_regression_724 | not portable | associated types / impl bounds regression | n/a |
| trait_impl_bound_regression_833_1 | not portable | associated types with trait bounds | n/a |
| trait_impl_bound_regression_848 | not portable | associated types with trait bounds | n/a |
| trait_self_bound | not portable | `Self: Sized`-style self bounds on traits | n/a |
| test_default1 | ported | gap (bug): erasing `@spec`/`@proof` methods leaves an empty trait/struct body, so `mojo build` fails | no (expect fail 1, got mojo failure) |
| test_default2 | ported | gap (bug): erasing `@spec`/`@proof` methods leaves an empty trait/struct body, so `mojo build` fails | no (expect ok, got mojo failure) |
| test_default3 | ported | gap (bug): erasing `@spec`/`@proof` methods leaves an empty trait/struct body, so `mojo build` fails | no (expect ok, got mojo failure) |
| test_default4 | ported | verdict matches only because of the empty-body erasure bug | yes (expect reject, got rejected at mojo) |
| test_default5 | not portable | trait default-method cycles/termination through impls, modes, or Rust moves (Verus encoding) | n/a |
| test_default6 | not portable | trait type parameters `T<A, B>` | n/a |
| test_default7 | ported | gap (bug): erasing `@spec`/`@proof` methods leaves an empty trait/struct body, so `mojo build` fails; also, default methods are copied into each struct, so the failing default body would be reported once per implementing struct | no (expect fail 1, got mojo failure) |
| test_default8 | not portable | `closed spec fn` visibility across module `m1` | n/a |
| test_default9 | not portable | trait default-method cycles/termination through impls, modes, or Rust moves (Verus encoding) | n/a |
| test_default10 | ported | gap (bug): erasing `@spec`/`@proof` methods leaves an empty trait/struct body, so `mojo build` fails; `impl T for bool` as struct B | no (expect ok, got mojo failure) |
| test_default11 | ported | verdict matches only because of the empty-body erasure bug; `impl T for bool` as struct B | yes (expect reject, got rejected at mojo) |
| test_default11b | not portable | trait default-method cycles/termination through impls, modes, or Rust moves (Verus encoding) | n/a |
| test_default11c | not portable | trait default-method cycles/termination through impls, modes, or Rust moves (Verus encoding) | n/a |
| test_default11d | not portable | trait default-method cycles/termination through impls, modes, or Rust moves (Verus encoding) | n/a |
| test_default12 | not portable | trait default-method cycles/termination through impls, modes, or Rust moves (Verus encoding) | n/a |
| test_default13 | ported | gap (bug): erasing `@spec`/`@proof` methods leaves an empty trait/struct body, so `mojo build` fails | no (expect ok, got mojo failure) |
| test_default14 | not portable | trait default-method cycles/termination through impls, modes, or Rust moves (Verus encoding) | n/a |
| test_default15 | not portable | trait default-method cycles/termination through impls, modes, or Rust moves (Verus encoding) | n/a |
| test_default16 | not portable | trait default-method cycles/termination through impls, modes, or Rust moves (Verus encoding) | n/a |
| test_default17 | not portable | trait default-method cycles/termination through impls, modes, or Rust moves (Verus encoding) | n/a |
| test_default18 | ported | `impl T for bool` as struct B | yes (expect ok, got ok) |
| test_default19 | not portable | modules (`mod m1`, `mod m2`) and `open spec fn` visibility | n/a |
| test_default20 | not portable | trait type parameter `T<A>` | n/a |
| associated_type_bound_lifetime_regression_955 | not portable | #[ignore]d in Verus; associated types with lifetimes | n/a |
| trait_encoding_soundness_experiments_1 | not portable | trait type parameters / encoding experiments | n/a |
| const_in_trait_typ_args | not portable | const generic arguments in trait type parameters | n/a |
| const_in_trait_typ_args2 | not portable | const generic arguments in trait type parameters | n/a |
| const_in_trait_typ_args3 | not portable | const generic arguments in trait type parameters | n/a |
| const_in_trait_typ_args_with_slice | not portable | const generic trait arguments with slices | n/a |
| const_in_trait_typ_args_with_assoc_type | not portable | const generic trait arguments with associated types | n/a |
| test_recursion_through_copy_impl_is_checked | not portable | recursion through Copy/Send/Sync impls | n/a |
| test_recursion_through_sync_impl_is_checked | not portable | recursion through Copy/Send/Sync impls | n/a |
| test_recursion_through_send_impl_is_checked | not portable | recursion through Copy/Send/Sync impls | n/a |
| trait_with_const_param_and_assoc_type | not portable | const trait parameters and associated types | n/a |
| static_resolution_to_blanket_impl_unsized_issue1657 | not portable | blanket impls over unsized types | n/a |
| unsized_self_ok | not portable | `?Sized` Self | n/a |
| unsized_self_ok_external | not portable | `?Sized` Self and external traits | n/a |
| usize_isize_type_id | not portable | Rust type identity of usize/u64 vs isize/i64 | n/a |
| trait_impl_typs_wf_check_issue1732 | not portable | `#[verifier::external]` types in trait impls | n/a |
| trait_impl_assoc_typs_wf_check | not portable | `#[verifier::external]` types in trait impls | n/a |
| trait_assoc_const1 | not portable | trait type parameters and `&str` associated consts with external_body | n/a |
| trait_assoc_const2 | not portable | associated const mode rules (Verus modes) | n/a |
| trait_assoc_const3 | not portable | associated const mode rules (Verus modes) | n/a |
| trait_assoc_const4 | not portable | associated const mode rules (Verus modes) | n/a |
| trait_assoc_const1_default | not portable | trait type parameters with associated const defaults | n/a |
| trait_assoc_const2_default | not portable | associated const mode rules (Verus modes) | n/a |
| trait_assoc_const3_default | not portable | associated const mode rules (Verus modes) | n/a |
| trait_assoc_const4_default | not portable | associated const mode rules (Verus modes) | n/a |
| const_trait | ported | Rust const traits as ordinary traits, `bool`/`()` impls as structs; gap (bug): spec twin of a static method is referenced without `Self::` (`m2v_spec_<f>` not found) | no (expect ok, got verus failure) |
| const_trait_ensures_fail | ported | Rust const traits as ordinary traits; gap (bug): spec twin of a static method is referenced without `Self::` (`m2v_spec_<f>` not found) | no (expect fail 1, got verus failure) |
| direct_concrete_call_trait_spec_only | not portable | `external_trait_specification` on external impls | n/a |
| direct_concrete_call_with_assume_specification | not portable | `assume_specification` on external impls | n/a |
| normalization_issue2350 | not portable | associated type normalization | n/a |
| test_rpitit_unsupported_no_panic | not portable | return-position `impl Trait` in traits | n/a |
| renamed_method_typ_param_issue3117 | not portable | proof trait methods with renamed method type parameters checked abstractly against a blanket `impl<A: One> T for S<A>`; mojo2verus monomorphizes and has no abstract impl check | n/a |
| renamed_method_typ_param_ok_issue3117 | not portable | method type-parameter renaming in a blanket impl (abstract check) | n/a |
| swapped_method_typ_params_issue3117 | not portable | swapped method type parameters in impls for u8/u16 (abstract check of generic proof methods) | n/a |
