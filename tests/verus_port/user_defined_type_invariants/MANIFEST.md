# user_defined_type_invariants.rs

90 cases: 26 ported, 64 not portable; 6/26 ported verdicts match Verus.

| case | status | reason / notes | verdict match |
|---|---|---|---|
| type_inv_conflict | not portable | type-invariant declaration/visibility well-formedness (Verus attribute rules) | n/a |
| type_inv_nonstruct | not portable | type-invariant declaration/visibility well-formedness (Verus attribute rules) | n/a |
| type_inv_defined_in_other_crate | not portable | type-invariant declaration/visibility well-formedness (Verus attribute rules) | n/a |
| type_inv_return_nonbool | not portable | type-invariant declaration/visibility well-formedness (Verus attribute rules) | n/a |
| type_not_spec_fn | not portable | type-invariant function must be `spec` (Verus attribute rule) | n/a |
| type_inv_trait_decl_fn | not portable | type-invariant declaration/visibility well-formedness (Verus attribute rules) | n/a |
| type_inv_trait_impl_fn | not portable | type-invariant declaration/visibility well-formedness (Verus attribute rules) | n/a |
| type_inv_no_recommends | not portable | type-invariant declaration/visibility well-formedness (Verus attribute rules) | n/a |
| type_inv_no_when | not portable | type-invariant declaration/visibility well-formedness (Verus attribute rules) | n/a |
| type_inv_wrong_num_args0 | not portable | type-invariant declaration/visibility well-formedness (Verus attribute rules) | n/a |
| type_inv_wrong_num_args2 | not portable | type-invariant declaration/visibility well-formedness (Verus attribute rules) | n/a |
| type_inv_extra_generic_args | not portable | type-invariant declaration/visibility well-formedness (Verus attribute rules) | n/a |
| type_inv_generic_args_wrong_order | not portable | type-invariant declaration/visibility well-formedness (Verus attribute rules) | n/a |
| type_inv_extra_trait_bounds | not portable | type-invariant declaration/visibility well-formedness (Verus attribute rules) | n/a |
| type_inv_lifetime_bounds | not portable | lifetime-bounded struct parameters in the invariant's impl | n/a |
| type_inv_type_cycle1 | not portable | type-invariant declaration/visibility well-formedness (Verus attribute rules) | n/a |
| type_inv_type_cycle_with_trait | not portable | type-invariant declaration/visibility well-formedness (Verus attribute rules) | n/a |
| test_ctors | ported | partial port (tracked fns dropped, expectation 2 of 4); gap (missing): `@wf` is only checked at call boundaries (arguments, `mut` args at exit, `__init__`), not at `@fieldwise_init` construction or field assignment of locals | no (expect fail 2, got ok) |
| test_ctor_spec_code | not portable | spec-mode struct literal in a proof fn (coercion detail); fragment has no struct definition | n/a |
| test_mut_ref_field_unwind_fail | not portable | `no_unwind` requirement (Rust unwinding) | n/a |
| test_mut_ref_field_nested_unwind_fail | not portable | `no_unwind` requirement (Rust unwinding) | n/a |
| mut_ref_tests | ported | gap (missing): `@wf` is only checked at call boundaries (arguments, `mut` args at exit, `__init__`), not at `@fieldwise_init` construction or field assignment of locals (field `mut` arguments of locals are not re-checked) | no (expect fail 5, got ok) |
| mut_ref_tests_with_tuples | not portable | `&mut t.0.j` on tuple elements: written as a faithful port would need tuple-of-struct field mut args; see test_normal_var_* for the tuple form | n/a |
| mut_ref_nested_calls | ported | partial port (test_nested_calls3 with a block-expression argument dropped, 1 of 2); gap (missing): `@wf` is only checked at call boundaries (arguments, `mut` args at exit, `__init__`), not at `@fieldwise_init` construction or field assignment of locals | no (expect fail 1, got ok) |
| mut_ref_nested_calls_fail | not portable | Rust borrow error | n/a |
| mut_ref_nested_calls_fail2 | not portable | Rust borrow error | n/a |
| mut_ref_nested_calls_fail3_two_phase_borrow | not portable | block expression `{ assert(false); 0 }` as an argument (Mojo has no block expressions); two-phase borrows | n/a |
| mut_ref_nested_calls_fail4_two_phase_borrow | not portable | block expression as an argument; two-phase borrows | n/a |
| mut_ref_nested_calls_fail5_two_phase_borrow | not portable | block expression with `use_type_invariant` as an argument | n/a |
| test_mut_ref_whole_ok | ported |  | yes (expect ok, got ok) |
| test_mut_ref_whole_fail | ported |  | yes (expect fail 1, got fail 1) |
| test_mut_ref_nested | ported | gap (missing): at exit of a `mut` function only the outer struct's @wf is checked, not the @wf of its struct fields (2 of 3) | no (expect fail 3, got fail 2) |
| test_mut_ref_nested_compound1 | ported | `use_type_invariant` implicit (@wf assumed of arguments) | yes (expect fail 1, got fail 1) |
| test_mut_ref_nested_compound2 | ported | `use_type_invariant` implicit (@wf assumed of arguments) | yes (expect fail 1, got fail 1) |
| test_mut_ref_nested_compound3 | ported |  | yes (expect fail 1, got fail 1) |
| test_mut_ref_assign_call | ported |  | yes (expect fail 2, got fail 2) |
| test_normal_var_whole_fail | ported | gap (missing): `@wf` is only checked at call boundaries (arguments, `mut` args at exit, `__init__`), not at `@fieldwise_init` construction or field assignment of locals | no (expect fail 1, got ok) |
| test_normal_var_nested | ported | gap (missing): assignment to a field of a tuple element (`y[0].x.i = ...`) is rejected (`unsupported assignment target`); gap (missing): `@wf` is only checked at call boundaries (arguments, `mut` args at exit, `__init__`), not at `@fieldwise_init` construction or field assignment of locals | no (expect fail 4, got translate failure) |
| test_normal_var_nested_compound1 | ported | gap (missing): assignment to a field of a tuple element (`y[0].x.i = ...`) is rejected (`unsupported assignment target`); gap (missing): `@wf` is only checked at call boundaries (arguments, `mut` args at exit, `__init__`), not at `@fieldwise_init` construction or field assignment of locals | no (expect fail 1, got translate failure) |
| test_normal_var_nested_compound2 | ported | gap (missing): `@wf` is only checked at call boundaries (arguments, `mut` args at exit, `__init__`), not at `@fieldwise_init` construction or field assignment of locals | no (expect fail 1, got ok) |
| test_normal_var_nested_compound3 | ported | gap (missing): `@wf` is only checked at call boundaries (arguments, `mut` args at exit, `__init__`), not at `@fieldwise_init` construction or field assignment of locals | no (expect fail 1, got ok) |
| test_normal_var_nested_compound4 | ported | gap (missing): assignment to a field of a tuple element (`y[0].x.i = ...`) is rejected (`unsupported assignment target`) | no (expect fail 1, got translate failure) |
| test_normal_var_nested_compound5 | ported | gap (missing): assignment to a field of a tuple element (`y[0].x.i = ...`) is rejected (`unsupported assignment target`) | no (expect fail 1, got translate failure) |
| test_normal_var_nested_compound6 | ported | gap (missing): assignment to a field of a tuple element (`y[0].x.i = ...`) is rejected (`unsupported assignment target`) | no (expect fail 1, got translate failure) |
| test_normal_var_assign_call | ported | gap (missing): assignment to a field of a tuple element (`y[0].x.i = ...`) is rejected (`unsupported assignment target`); gap (missing): `@wf` is only checked at call boundaries (arguments, `mut` args at exit, `__init__`), not at `@fieldwise_init` construction or field assignment of locals | no (expect fail 4, got translate failure) |
| assignment_to_spec_code_ok | not portable | mutation of a spec-mode local struct inside a proof fn (Mojo @proof bodies have no mutable locals) | n/a |
| assignment_to_tracked_needs_check | not portable | tracked struct with ghost fields | n/a |
| assignment_to_tracked_needs_check_nested_with_ghost | not portable | tracked/ghost structs | n/a |
| test_with_generics | ported | gap (design): generic functions are verified only per instantiation; an uninstantiated generic body is never checked; gap (missing): `@wf` is only checked at call boundaries (arguments, `mut` args at exit, `__init__`), not at `@fieldwise_init` construction or field assignment of locals | no (expect fail 4, got ok) |
| test_with_generics_and_traits | ported | `impl Tr for u8` as a wrapper struct U8; gap (bug): erasing `@spec`/`@proof` methods leaves an empty trait/struct body, so `mojo build` fails; gap (design): generic functions are verified only per instantiation; an uninstantiated generic body is never checked | no (expect fail 4, got mojo failure) |
| test_body_is_closed | not portable | `closed spec fn` invariant visible only inside module `m` | n/a |
| test_inv_is_private1 | not portable | type-invariant declaration/visibility well-formedness (Verus attribute rules) | n/a |
| test_inv_is_private2 | not portable | type-invariant declaration/visibility well-formedness (Verus attribute rules) | n/a |
| test_inv_is_private3 | not portable | type-invariant declaration/visibility well-formedness (Verus attribute rules) | n/a |
| test_inv_implies_fields_private_to_crate | not portable | type-invariant declaration/visibility well-formedness (Verus attribute rules) | n/a |
| test_enum | not portable | type invariant on a Rust enum (Mojo Variant cannot carry @wf) | n/a |
| test_union_not_supported | not portable | Rust unions | n/a |
| ctor_in_dual_exec_spec_const | not portable | dual exec/spec `const` item | n/a |
| get_assumption | ported | partial port (tracked/proof variants that verify dropped); gap (missing): `@wf` is only checked at call boundaries (arguments, `mut` args at exit, `__init__`), not at `@fieldwise_init` construction or field assignment of locals | no (expect fail 2, got ok) |
| get_assumption_fail_moved | not portable | `use_type_invariant` misuse errors (Rust move/init errors, Ghost<_>, privacy) | n/a |
| get_assumption_fail_uninitialized | not portable | `use_type_invariant` misuse errors (Rust move/init errors, Ghost<_>, privacy) | n/a |
| get_assumption_fail_uninitialized_proof_mode | not portable | `use_type_invariant` misuse errors (Rust move/init errors, Ghost<_>, privacy) | n/a |
| get_assumption_fail_not_datatype | not portable | `use_type_invariant` misuse errors (Rust move/init errors, Ghost<_>, privacy) | n/a |
| get_assumption_fail_no_invariant | not portable | `use_type_invariant` misuse errors (Rust move/init errors, Ghost<_>, privacy) | n/a |
| get_assumption_fail_private_invariant | not portable | `use_type_invariant` misuse errors (Rust move/init errors, Ghost<_>, privacy) | n/a |
| get_assumption_fail_ghost_type | not portable | `use_type_invariant` misuse errors (Rust move/init errors, Ghost<_>, privacy) | n/a |
| assert_type_inv_assign_ghost_type | not portable | `Ghost<X>` / `Tracked<X>` wrappers and `y@ = ...` | n/a |
| test_mut_nested_tup | ported | partial port (tracked proof fns dropped; test4/test5 dropped: Mojo rejects aliasing `mut` args `t.i[0], t.i[1]`; 2 of 6); gap (missing): `t.i[1] = 3` on a Tuple field is rejected (`subscript assignment on Tuple`) | no (expect fail 2, got translate failure) |
| test_tracked_tuples | not portable | tracked tuples in proof fns | n/a |
| type_inv_const_params | ported | @wf uses the struct parameter `N` (`Self.N` unknown in @wf); gap (missing): `@wf` is only checked at call boundaries (arguments, `mut` args at exit, `__init__`), not at `@fieldwise_init` construction or field assignment of locals; test3 is generic (gap (design): generic functions are verified only per instantiation; an uninstantiated generic body is never checked) | no (expect fail 2, got ok) |
| type_inv_const_params_wrong_type | not portable | type-invariant declaration/visibility well-formedness (Verus attribute rules) | n/a |
| mut_ref_not_supported | not portable | Verus limitation error on `&mut`/`ref mut` patterns into invariant structs (no Mojo counterpart for ref-mut patterns) | n/a |
| mut_ref_not_supported2 | not portable | Verus limitation error on `&mut`/`ref mut` patterns into invariant structs (no Mojo counterpart for ref-mut patterns) | n/a |
| mut_ref_not_supported_match1 | not portable | Verus limitation error on `&mut`/`ref mut` patterns into invariant structs (no Mojo counterpart for ref-mut patterns) | n/a |
| mut_ref_not_supported_match2 | not portable | Verus limitation error on `&mut`/`ref mut` patterns into invariant structs (no Mojo counterpart for ref-mut patterns) | n/a |
| mut_ref_not_supported_let1 | not portable | Verus limitation error on `&mut`/`ref mut` patterns into invariant structs (no Mojo counterpart for ref-mut patterns) | n/a |
| mut_ref_not_supported_let2 | not portable | Verus limitation error on `&mut`/`ref mut` patterns into invariant structs (no Mojo counterpart for ref-mut patterns) | n/a |
| use_type_invariant_in_arg | not portable | Rust borrow error | n/a |
| use_type_invariant_in_arg_no_lifetime | not portable | block expression with `use_type_invariant` as an argument | n/a |
| array_of_structs | ported | `[A; 2]` as `Array[A, 2]`; gap (missing): `@wf` is only checked at call boundaries (arguments, `mut` args at exit, `__init__`), not at `@fieldwise_init` construction or field assignment of locals | no (expect fail 2, got ok) |
| struct_of_array | ported | `[u64; 2]` field as `Array[UInt64, 2]`; gap (missing): `@wf` is only checked at call boundaries (arguments, `mut` args at exit, `__init__`), not at `@fieldwise_init` construction or field assignment of locals | no (expect fail 2, got ok) |
| struct_of_vec | not portable | tests a Verus limitation (`Vec` fields unsupported, every access fails); mojo2verus models List fields, so the verdict is not a target | n/a |
| with_reborrow | not portable | `let x_ref = &mut x` reborrows and tracked proof-mode `&mut` | n/a |
| with_tracked_wrapper | not portable | `Tracked<&mut u64>` arguments | n/a |
| visibility_issue2171 | not portable | type-invariant declaration/visibility well-formedness (Verus attribute rules) | n/a |
| mut_ref_to_struct_behind_array_elem | not portable | Verus limitation error on `&mut`/`ref mut` patterns into invariant structs (no Mojo counterpart for ref-mut patterns) | n/a |
| mut_ref_to_struct_behind_drop_struct | not portable | Rust `Drop` impl rules (opens_invariants / no_unwind) | n/a |
| mut_ref_to_struct_behind_drop_struct2 | not portable | Rust `Drop` impl rules (opens_invariants / no_unwind) | n/a |
| assignment_in_use_type_invariant_issue3137 | not portable | tracked structs / atomic invariants with `use_type_invariant` block expressions | n/a |
| atmoic_invariant_early_exit_issue3137 | not portable | tracked structs / atomic invariants with `use_type_invariant` block expressions | n/a |
