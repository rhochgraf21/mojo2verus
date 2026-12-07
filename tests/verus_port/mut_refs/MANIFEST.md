# mut_refs.rs

118 cases: 5 ported, 113 not portable. Ported verdicts matching Verus: 5/5.

Nearly every case tests Verus' new mutable-reference model: `&mut` values in locals, tuples, structs, arrays
and options; reborrows and two-phase borrows; resolution points (`has_resolved`); prophecy (`final`,
`mut_ref_future`, `after_borrow`). Mojo has no first-class mutable references (only `mut` arguments and
read-only `ref` aliases), so none of these can be written. Many also use block expressions (`x[{a = 1; 0}]`) or
`loop {}` / `return` as expressions, which Mojo lacks.

| case | status | reason / notes | verdict match |
|---|---|---|---|
| test_basic | not portable | `&mut` locals (`let x_ref = &mut x`) and `has_resolved` resolution points; reborrows; `&mut` in struct fields | n/a |
| test_paren_ctors_with_mut_refs | not portable | `&mut` stored in a tuple-struct field; `has_resolved` | n/a |
| test_spec_functions_ok | not portable | prophecy builtins in spec fns (`mut_ref_current`/`mut_ref_future`/`final`/`has_resolved`, `#[verifier::prophetic]`) on `&mut` values | n/a |
| test_mut_ref_future_proph | not portable | prophecy builtins in spec fns (`mut_ref_current`/`mut_ref_future`/`final`/`has_resolved`, `#[verifier::prophetic]`) on `&mut` values | n/a |
| test_fin_proph | not portable | prophecy builtins in spec fns (`mut_ref_current`/`mut_ref_future`/`final`/`has_resolved`, `#[verifier::prophetic]`) on `&mut` values | n/a |
| test_resolved_proph | not portable | prophecy builtins in spec fns (`mut_ref_current`/`mut_ref_future`/`final`/`has_resolved`, `#[verifier::prophetic]`) on `&mut` values | n/a |
| test_after_borrow_proph | not portable | `after_borrow` with a `&mut` local | n/a |
| test_after_borrow_ok | not portable | `after_borrow` with a `&mut` local | n/a |
| test_after_borrow_bad_expr | not portable | `after_borrow` with a `&mut` local | n/a |
| mut_ref_not_extensional | not portable | equality / extensional equality of two `&mut` values themselves (`a == b` on references), `mut_ref_current`/`mut_ref_future` | n/a |
| test_resolved_axioms | not portable | `has_resolved` axioms, tracked values | n/a |
| test_resolve_axioms_in_context | not portable | `&mut` locals (`let x_ref = &mut x`) and `has_resolved` resolution points | n/a |
| test_nested_mut_refs | not portable | `&mut &mut` locals and reborrows | n/a |
| test_structs_and_boxes | not portable | `&mut` locals (`let x_ref = &mut x`) and `has_resolved` resolution points; `Box` | n/a |
| test_structs_and_boxes_double_nested | not portable | `has_resolved` on structs/boxes holding `&mut` | n/a |
| control_flow_match_on_never | not portable | `&mut` locals (`let x_ref = &mut x`) and `has_resolved` resolution points; never type | n/a |
| control_flow_conditional | not portable | `&mut` locals (`let x_ref = &mut x`) and `has_resolved` resolution points | n/a |
| control_flow_conditional_2 | not portable | `&mut` locals (`let x_ref = &mut x`) and `has_resolved` resolution points | n/a |
| control_flow_conditional_with_pair | not portable | `&mut` locals (`let x_ref = &mut x`) and `has_resolved` resolution points; tuples of `&mut` | n/a |
| control_flow_bin_ops_short_circuiting | not portable | `&mut` locals (`let x_ref = &mut x`) and `has_resolved` resolution points; block expressions inside `&&`/`||` | n/a |
| control_flow_bin_ops_short_circuiting2 | not portable | `&mut` locals (`let x_ref = &mut x`) and `has_resolved` resolution points; block expressions inside `&&`/`||` | n/a |
| uninitialized | not portable | deferred-initialized `&mut` local (`let x_ref: &mut u64;`) and `has_resolved` | n/a |
| control_flow_never | not portable | `&mut` locals (`let x_ref = &mut x`) and `has_resolved` resolution points | n/a |
| let_decl_partial_move | not portable | struct of tuples of `&mut`, destructuring partial move | n/a |
| place_behind_mut_ref_doesnt_resolve | not portable | `&mut` locals (`let x_ref = &mut x`) and `has_resolved` resolution points | n/a |
| temporaries_with_semantically_trivial_ops | not portable | `*(&mut <temporary>) = v` (mutable borrows of temporaries, `Box`/`Rc`/`Arc`, raw pointers) | n/a |
| test_params | not portable | `mut_ref_current`/`mut_ref_future`/`has_resolved` of a `&mut` parameter (test3_fails asserts `has_resolved(x)`; cannot be expressed) | n/a |
| test_params_with_reborrow | not portable | reborrows of `&mut` params into locals; prophecy builtins | n/a |
| test_param_nested | not portable | `&mut &mut u64` parameter | n/a |
| test_param_nested_with_return_stmt | not portable | `&mut &mut u64` parameter | n/a |
| auto_coerce_to_shr_borrow | not portable | `&mut` locals (`let x_ref = &mut x`) and `has_resolved` resolution points; auto-coercion `&mut` -> `&` | n/a |
| test_moves_via_let_decl | not portable | moves of `&mut` values via `let`; `has_resolved` | n/a |
| test_moves_via_fn_arg | not portable | moves of `&mut` values via fn args; `has_resolved` | n/a |
| copy_from_behind_mut_ref_doesnt_leave_anything_uninitialized | not portable | `&mut` locals (`let x_ref = &mut x`) and `has_resolved` resolution points | n/a |
| two_phase_borrow_resolving | not portable | two-phase borrows of `&mut` locals; `has_resolved` | n/a |
| two_phase_borrow_basic | not portable | two-phase borrow of a `&mut` local (`call(a_ref, *a_ref)`) | n/a |
| two_phase_lifetime_error | not portable | Rust borrow error on a reborrow of a `&mut` local | n/a |
| two_phase_lifetime_error_generic | not portable | Rust move error on a `&mut` local | n/a |
| two_phase_receiver_struct | not portable | half of the functions call methods through a `&mut` local (`x_ref.method_call(x_ref.a + 20)`) | n/a |
| two_phase_arrays_slices | not portable | two-phase borrows through `&mut` slices/arrays locals, prophecy builtins | n/a |
| two_phase_vec | ported | `mut j: List[X]`; Mojo accepts `j[0].method_call(j[0].a)`, but the translation keeps the call shape and rustc rejects it with E0502 (the same borrow error Verus reports). GAP (bug): a valid Mojo program is rejected by rustc after translation (the argument should be evaluated into a temporary before the `&mut j[0]` borrow); the verdict matches only by coincidence | yes (reject) |
| two_phase_ctor | not portable | `&mut` stored in a tuple struct (`Pair(a_ref, *a_ref)`) | n/a |
| two_phase_tuple | not portable | tuple of `&mut` (`(a_ref, *a_ref)`) | n/a |
| two_phase_struct | not portable | struct field of `&mut` type | n/a |
| two_phase_proof_code | not portable | tracked `&mut` locals in proof code | n/a |
| struct_mut_ref_pair_immut_ref | not portable | struct holding `&mut (u64, &(u64, u64))` | n/a |
| calls_unwind_extra_cfg_edge | not portable | `&mut &mut` params, `no_unwind`, `has_resolved` | n/a |
| has_resolved_for_struct_with_drop_impl | not portable | `has_resolved` and `Drop` impls | n/a |
| has_resolved_field_of_struct_with_drop_impl | not portable | `has_resolved` and `Drop` impls | n/a |
| assign_op_to_mut_ref | not portable | `&mut` locals (`let x_ref = &mut x`) and `has_resolved` resolution points (compound assignment through them) | n/a |
| ctor_with_update_tail | not portable | struct update tails holding `&mut`; `has_resolved` | n/a |
| shr_bor_of_pair_of_mut_bor | not portable | enum holding `&(u64, &mut u64)` | n/a |
| fin_keyword | not portable | `final(x)` / `mut_ref_future(x)` in a body assertion (prophecy) | n/a |
| fin_keyword2 | not portable | `final` of a `&mut bool` (Verus error) | n/a |
| resolve_places_with_projection_types | not portable | `has_resolved` on places with associated-type projections | n/a |
| place_that_doesnt_return | not portable | block expressions of type `!` producing `&mut` places | n/a |
| compound_op_that_doesnt_return | not portable | arrays of `&mut`, block expressions with `loop {}`/`return` as operands | n/a |
| call_with_args_that_dont_return | not portable | `loop {}` / `return` as call arguments (expressions of type `!`), prophecy builtins | n/a |
| ctor_with_args_that_dont_return | not portable | `loop {}` / `return` as ctor arguments, prophecy builtins | n/a |
| mut_ref_with_implicit_box_deref | not portable | `&mut` local walking a `Box` list (`cur = &mut ...`) | n/a |
| mut_ref_snapshot | not portable | ghost snapshot of a `&mut` local, prophecy builtins | n/a |
| backwards_compat | ported | `deprecated_postcondition_mut_ref_style(true)` (`*a` in ensures = final value) is the meaning of `a` in a Mojo `@ensures`; attribute dropped | yes |
| backwards_compat_unwrapped_param | not portable | `Tracked<&mut Ghost<u8>>` parameters | n/a |
| backwards_compat_fail | not portable | Verus attribute error (`final` under `deprecated_postcondition_mut_ref_style`) | n/a |
| backwards_compat_fail2 | not portable | Verus attribute error (bare `a` of a `&mut` param in ensures) | n/a |
| false_two_phase | not portable | tracked `&mut` locals, Rust borrow error | n/a |
| false_two_phase2 | not portable | tracked `&mut` values | n/a |
| overwrite_reborrowed_mut_ref | not portable | re-assigning a reborrowed `&mut` local | n/a |
| overwrite_reborrowed_mut_ref_match_guard | not portable | re-assigning a `&mut` local in a match guard | n/a |
| overwrite_in_slice_index_after_index_read | not portable | re-seating a `&mut` slice local inside an index expression (Rust error) | n/a |
| overwrite_in_slice_index_after_index_assign | not portable | same | n/a |
| overwrite_in_slice_index_after_index_mut_ref | not portable | same | n/a |
| overwrite_two_phase_borrow | not portable | two-phase borrows through a `&mut` local re-assigned in an argument block expression | n/a |
| overwrite_two_phase_borrow2 | not portable | two-phase borrows through a `&mut` local re-assigned in an argument block expression | n/a |
| overwrite_two_phase_borrow3 | not portable | two-phase borrows through a `&mut` local re-assigned in an argument block expression | n/a |
| overwrite_two_phase_borrow4 | not portable | two-phase borrows through a `&mut` local re-assigned in an argument block expression | n/a |
| overwrite_two_phase_borrow5 | not portable | two-phase borrows through a `&mut` local re-assigned in an argument block expression | n/a |
| overwrite_two_phase_borrow6 | not portable | two-phase borrows through a `&mut` local re-assigned in an argument block expression | n/a |
| overwrite_two_phase_borrow7 | not portable | two-phase borrows through a `&mut` local re-assigned in an argument block expression | n/a |
| overwrite_two_phase_borrow8 | not portable | two-phase borrows through a `&mut` local re-assigned in an argument block expression | n/a |
| overwrite_two_phase_borrow9 | not portable | two-phase borrows through a `&mut` local re-assigned in an argument block expression | n/a |
| overwrite_two_phase_borrow10 | not portable | two-phase borrows through a `&mut` local re-assigned in an argument block expression | n/a |
| overwrite_two_phase_borrow11 | not portable | two-phase borrows through a `&mut` local re-assigned in an argument block expression | n/a |
| overwrite_two_phase_borrow12 | not portable | two-phase borrows through a `&mut` local re-assigned in an argument block expression | n/a |
| overwrite_two_phase_borrow13 | not portable | two-phase borrows through a `&mut` local re-assigned in an argument block expression | n/a |
| overwrite_vec_while_indexing | not portable | assigning `a` inside its own index block expression (`a[{a = b; 0}]`, Rust error); Mojo has no block expressions | n/a |
| overwrite_vec_while_indexing2 | not portable | re-assigning a `&mut` local inside an index / ctor-tail / scrutinee block expression while it is borrowed | n/a |
| overwrite_vec_during_indexing3 | not portable | re-assigning a `&mut` local inside an index / ctor-tail / scrutinee block expression while it is borrowed | n/a |
| overwrite_during_indexing | not portable | re-assigning a `&mut` local inside an index / ctor-tail / scrutinee block expression while it is borrowed | n/a |
| overwrite_during_indexing_fails | not portable | re-assigning a `&mut` local inside an index / ctor-tail / scrutinee block expression while it is borrowed | n/a |
| overwrite_during_indexing2 | not portable | re-assigning a `&mut` local inside an index / ctor-tail / scrutinee block expression while it is borrowed | n/a |
| overwrite_during_indexing2_fails | not portable | re-assigning a `&mut` local inside an index / ctor-tail / scrutinee block expression while it is borrowed | n/a |
| overwrite_during_ctor_tail | not portable | re-assigning a `&mut` local inside an index / ctor-tail / scrutinee block expression while it is borrowed | n/a |
| overwrite_during_ctor_tail_fails | not portable | re-assigning a `&mut` local inside an index / ctor-tail / scrutinee block expression while it is borrowed | n/a |
| overwrite_during_scrutinee | not portable | re-assigning a `&mut` local inside an index / ctor-tail / scrutinee block expression while it is borrowed | n/a |
| overwrite_during_scrutinee_fails | not portable | re-assigning a `&mut` local inside an index / ctor-tail / scrutinee block expression while it is borrowed | n/a |
| resolution_move_from_array_error | ported | `X(Movable)`, `Array[X, 2]`; Mojo rejects the implicit copy of `t[0]` | yes (reject) |
| resolution_move_from_array_error2 | ported | same | yes (reject) |
| resolution_move_from_array_error3 | ported | struct update tail -> `Pair(a=X(), b=t[0].b)`; Mojo rejects the implicit copy | yes (reject) |
| not_extensional_equ | not portable | equality of two `&mut` proof-fn params, `mut_ref_current`/`mut_ref_future` | n/a |
| final_is_not_decreases | not portable | `Ghost<&'static mut Rec>` cycles, `final`, `decreases_to!` | n/a |
| assoc_projection_nested_trait_mut_ref_regression | not portable | `Tracked<&mut u64>`, tracked locals, associated types | n/a |
| assoc_projection_two_mut_fields_regression | not portable | `Tracked<&mut u64>`, tracked locals, associated types | n/a |
| assoc_projection_generic_datatype_regression | not portable | `Tracked<&mut ...>`, tracked locals, associated types | n/a |
| proof_fn_returns_mut_ref | not portable | proof fn returning a tracked `&mut` | n/a |
| async_could_get_cancelled | not portable | `&mut &mut` in async fns, `has_resolved` | n/a |
| test_local_invariant | not portable | local invariants holding `&mut Ghost` | n/a |
| test_local_invariant2 | not portable | local invariants holding `&mut Ghost` | n/a |
| test_local_invariant_control_flow | not portable | local invariants, `&mut` locals | n/a |
| mut_ref_assign_in_rhs | not portable | `&mut` locals (`let x_ref = &mut x`) and `has_resolved` resolution points written in an assignment RHS | n/a |
| compound_op_primitive_evaluation_order | not portable | block expressions in index and RHS of `+=` (Mojo has none); `&mut` locals | n/a |
| compound_op_overloaded_evaluation_order | not portable | overloaded `AddAssign` with Verus spec traits; block expressions; `&mut` locals | n/a |
| coarse_grained | not portable | tuple of `&mut` locals, `has_resolved` | n/a |
| trivial_resolve | not portable | `has_resolved` of a plain value | n/a |
| typ_param_resolve | not portable | `has_resolved` of a param | n/a |
| option_resolve | not portable | `has_resolved` of an enum param | n/a |
| mut_ref_in_return_stmt_unit_return | not portable | `Tracked<&mut int>` params | n/a |
| if_with_no_else_issue3187 | not portable | `Option<&mut u64>` local holding a moved `&mut` | n/a |
