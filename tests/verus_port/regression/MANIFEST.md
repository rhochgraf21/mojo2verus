# regression.rs

85 cases: 24 ported, 61 not portable. Ported verdicts matching Verus: 20/24.

Mapping notes: `hide(f)` at the start of a body -> `f` declared `@opaque`; `uninterp spec fn` -> `@spec @trusted`
with a `...` body; `Set::empty().insert(1)` -> ghost set literal `{1}`; `assert forall .. by {}` -> `prove(forall(..))`.

| case | status | reason / notes | verdict match |
|---|---|---|---|
| test_189a | ported | | yes |
| test_189b | ported | explicit `different_set[Int32]` | NO: translate failure "argument `s` expects Set[Int32], got Set[int]" — `Set[Int32]()` in a spec is typed `Set[int]` (bug); also `exists` over a `Set[Int32]` binder needed a comptime alias ("quantifier type must be a type name") |
| test_verifier_truncate_allowed_on_cast | ported | `#[verifier(truncate)] a as u8` -> `UInt8(a)` | yes |
| test_hygienic_identifiers_regression_279 | not portable | macro_rules! hygiene | n/a |
| test_bad_span_for_postcondition_failure_regression_281 | not portable | `#[ignore]`d in Verus | n/a |
| fields_from_macros_not_treated_as_distinct_identifiers | not portable | macro_rules! hygiene of field names | n/a |
| parse_named_return_type_with_comma_in_type_args | ported | `Map<int, int>` -> `Dict[Int, Int]` | NO: translate failure "constructing a Dict in a spec" (missing feature: spec Map values) |
| forall_in_ensures_with_return_keyword_regression_216 | ported | | yes |
| reveal_func_unused_from_other_module_issue_411 | not portable | Rust modules (`mod X`, `X::foo` paths) | n/a |
| reveal_exec_fn_issue_411 | ported | | yes |
| reveal_proof_fn_issue_411 | ported | | yes |
| let_with_parens_issue_260 | ported | `let (x): usize` -> `var x: UInt` | yes |
| use_statement_of_spec_fn_issue293 | not portable | nested modules, `use` of a spec fn, unit-returning uninterp fn | n/a |
| is_variant_in_exec_issue_341 | not portable | `#[is_variant]` generated spec accessors (mode error) | n/a |
| reveal_non_opaque_issue236_1 | ported | `hide` -> `@opaque` | yes |
| reveal_non_opaque_issue236_2 | ported | `hide` -> `@opaque` | yes |
| reveal_with_fuel_non_opaque_non_recursive_issue236_373_pass | ported | | yes |
| reveal_with_fuel_non_opaque_non_recursive_issue236_373_fail | ported | | yes |
| call_spec_fn_from_external_body_issue_257 | not portable | an exec body calling a spec fn under `--compile`; Mojo erases spec fns before `mojo build` | n/a |
| air_function_names_issue_376 | not portable | recursive enum through `Box` with `box` patterns | n/a |
| parse_empty_requires_ensure_invariant | not portable | Verus syntax test (empty `requires`/`ensures`/`invariant` clauses) | n/a |
| const_name_in_lifetime_generate_regression_563 | not portable | `spec const`, `external_body` struct, `arbitrary()` | n/a |
| nat_no_use_builtin_issue575 | not portable | crate import options (`no-auto-import-verus_builtin`) | n/a |
| poly_invalid_air_regression_577 | ported | | yes |
| poly_has_type_regression_577 | not portable | tracked struct, `tracked &mut`, proof fn in trait, `=~=` | n/a |
| def_id_names_for_builtins_regression_588 | not portable | crate import options | n/a |
| typ_invariants_with_typ_decorations_issue604 | not portable | `Ghost<PageId>` struct field | n/a |
| test_trait_impl_for_same_name_issue314 | not portable | trait impl for a `spec_fn` type alias | n/a |
| test_broadcast_forall_import_issue471 | not portable | `Seq::to_set().finite()`, broadcast imports | n/a |
| test_attr_parsing_387_discussioncomment_6611094_1 | not portable | Verus attribute parsing | n/a |
| test_attr_parsing_387_discussioncomment_6611094_2 | not portable | Verus attribute parsing | n/a |
| test_attr_parsing_regression_684 | not portable | Verus attribute parsing | n/a |
| test_attr_parsing_387_discussioncomment_6611094_3 | not portable | Verus attribute parsing | n/a |
| test_empty_recommends_387_discussioncomment_5670055 | not portable | Verus syntax test (empty `recommends`) | n/a |
| test_empty_recommends_387_discussioncomment_6117310_1 | not portable | `open` on an exec fn (Verus visibility/mode syntax) | n/a |
| test_unwrapped_tracked_wrong_span_387_discussioncomment_6733203_2 | not portable | `Tracked` / `let tracked` | n/a |
| test_unwrapped_ghost_unintended_387_discussioncomment_6680621 | not portable | `let ghost` + `Ghost(..)` warning | n/a |
| str_len_contradiction_from_suspect_unsoundness_report | not portable | `Seq<char>` views of `&str` literals, `reveal_strlit` | n/a |
| test_reveal_type_args_regression_704 | ported | `impl X for int` -> trait bound `Intable` | NO: rustc E0425 "cannot find value `foo`" — reveal of a generic opaque spec fn (bug) |
| test_lifetime_constructor_regression_768 | ported | | yes |
| lifetime_generate_assoc_type_regression_769 | not portable | associated types bound on a generic struct, lifetime generation | n/a |
| zulip_rc_clone | not portable | `Rc<Vec<u8>>` clone (exercises Rust lifetime generation) | n/a |
| test_fn_with_ref_arguments_1 | ported | `F: Fn(&X) -> bool` -> `Some[def(X) -> Bool]` | yes |
| test_fn_with_ref_arguments | ported | | yes |
| zulip_external_body_clone_regression_800_1 | not portable | `Rc` with `(*rc)@` views | n/a |
| zulip_external_body_clone_regression_800_2 | not portable | `Rc` views | n/a |
| assert_forall_trigger_regression_824 | ported | | yes |
| inside_of_ghost_processed_as_ghost_issue815 | not portable | `when_used_as_spec`, `Ghost(..)` exec values | n/a |
| use_import_is_not_supported_in_traits_or_impls | not portable | state_machine! | n/a |
| lifetime_generate_trait_lifetime_arg | not portable | trait lifetime parameters | n/a |
| lifetime_generate_trait_lifetime_arg_supported | not portable | trait lifetime parameters, associated types | n/a |
| axiom_ordering_patched | not portable | modules, generic trait over `View`, associated `T::V` | n/a |
| tuple_impl_regression_869 | not portable | trait impls for tuple types with associated types | n/a |
| nested_macros_regression_866 | not portable | macro_rules! wrapping verus!, `=~~=` / `!~=` | n/a |
| trait_proof_using_own_lemma | not portable | proof fns in traits across modules, external_body struct | n/a |
| panic_external_by_default_regression893 | not portable | enums with named fields, `arbitrary()`, `unreached()`, `&Option` `as_ref` | n/a |
| closure_projection_regression_910 | not portable | associated types, `Map`, `Seq::new`, `spec_fn` values | n/a |
| parsing_unit_ret_type_issue937 | not portable | Rust path-syntax test (`::std::primitive::bool` returns) | n/a |
| syntax_named_return_type_issue603 | not portable | `spec_fn` return values, `Ghost` closures | n/a |
| struct_with_updater_and_tuple_type_in_field_issue857 | not portable | struct update syntax `..s1`, `Set<(int, int)>` | n/a |
| struct_with_updater_and_typ_subst_in_field_issue956 | not portable | struct update syntax on a generic struct | n/a |
| seq_add_axiom_issue990 | not portable | `s2[-1]` out-of-range spec indexing; in Mojo `xs[-1]` means the last element | n/a |
| external_module_issue618 | not portable | `#[verifier::external]` module | n/a |
| arithmetic_trigger_choose_issue923 | ported | | yes |
| slice_of_tuple_issue1259 | ported | `&[(u32, u32)]` -> `List[Tuple[UInt32, UInt32]]` (yes); Span variant `slice_of_tuple_issue1259__span.mojo` with `Span[Tuple[UInt32, UInt32], _]`: gap (missing feature) "unsupported type" (no) | yes |
| external_body_trait_item_issue1134 | not portable | raw pointer casts, `slice::from_raw_parts` in an external_body trait item | n/a |
| hide_not_at_start_of_body_issue1365 | not portable | position of a `hide` statement (Mojo port has no `hide`) | n/a |
| reveal_trait_method_of_prim_ty | not portable | trait impl for `u64` | n/a |
| const_in_array_types_regression_1334 | ported | | yes |
| fieldless_enum_regression_1339 | not portable | enum with explicit discriminants | n/a |
| verus_macro_in_impl_block_issue1461 | not portable | placement of the verus! macro | n/a |
| verus_macro_in_impl_block_issue1461_traits | not portable | placement of the verus! macro | n/a |
| impl_of_partialeq_ignored_regression_1466 | ported | `impl PartialEq` -> `__eq__` | yes |
| derive_regression_1575 | not portable | `#[derive]` on fieldless enums | n/a |
| field_update_regression_1591 | ported | `Map::empty().insert(k, false)` -> ghost dict literal | NO: translate failure "unsupported: dict literal / empty braces" (missing feature: spec Map values) |
| test_no_unsupported_trait_imports | not portable | `extern type`, trait impl for raw pointer | n/a |
| subst_in_traits | not portable | proof fn in a trait, spec let/`->` in ensures | n/a |
| well_formed_typ_check_issue1399 | not portable | `#[verifier::external]` enum | n/a |
| well_formed_pattern_check_issue1741 | not portable | external_body enum pattern | n/a |
| test_modules_nested_in_items_external_code | not portable | modules nested in closures in unverified code | n/a |
| overlapping_labels_between_block_and_loop | not portable | labeled blocks | n/a |
| tuple_copy_bound_issue2211 | ported | partial: `T: Copy` -> `ImplicitlyCopyable`; tuple-of-references call omitted | yes |
| no_verus_attribute_warning_issue2211 | not portable | verifier attribute on a non-verus module | n/a |
| reveal_strlit_standalone_issue2987 | not portable | `reveal_strlit` | n/a |
| no_verify_build_sst_no_buckets | not portable | command-line options (`--no-verify --build-sst`) | n/a |
