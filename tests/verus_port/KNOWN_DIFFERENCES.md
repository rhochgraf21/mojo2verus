# Known differences between mojo2verus and Verus on ported tests

Each row is a ported case whose verdict differs from Verus's for a reviewed, deliberate reason (none is a
soundness problem: every case that verifies where Verus fails was analysed). `tests/run_verus_port.py`
reports these separately from other mismatches.

| port | category | reason |
|---|---|---|
| `adts/test_update2_fails.mojo` | spec twins | a pure executable function without `@ensures` exposes its body to callers through its automatic spec version (Verus treats it as opaque) |
| `bitvector/div0_underspecified.mojo` | division by zero | mojo2verus specifies `x // 0 == 0` (Mojo's run-time result); Verus leaves it unspecified |
| `bitvector/mod0_underspecified.mojo` | division by zero | mojo2verus specifies `x % 0 == 0` (Mojo's run-time result); Verus leaves it unspecified |
| `bitvector/test_shl_signed_unsupported.mojo` | signed shift amounts | spec shifts by a signed amount are allowed (cast to u32, as the executable shifts do); Verus rejects them |
| `bitvector/test_shr_signed_unsupported.mojo` | signed shift amounts | spec shifts by a signed amount are allowed (cast to u32, as the executable shifts do); Verus rejects them |
| `exec_termination/recursive_exec_function_with_decreases_clause_exec_allows_no_decreases_clause_fails.mojo` | error count | the termination failure is also reported in the function's automatic spec version |
| `float/cast_same_float_identity.mojo` | port semantics | Mojo float `==` is IEEE (false for NaN) and opaque to proofs; Verus compares bit patterns |
| `float/f32_neg.mojo` | float negation | mojo2verus models float negation (an opaque prelude function); Verus rejects `-x` on floats |
| `generics/const_generics_int_ranges.mojo` | monomorphization | generic code is verified per instantiation; a generic function or default method that is never instantiated is never checked (and a failure is reported once per instance) |
| `integer_ring/div_by_zero_fail.mojo` | not comparable | Verus's integer_ring tests are #[ignore]d unless Verus is built with Singular (not installed here) |
| `integer_ring/gt_not_supported.mojo` | not comparable | Verus's integer_ring tests are #[ignore]d unless Verus is built with Singular (not installed here) |
| `integer_ring/lt_not_supported.mojo` | not comparable | Verus's integer_ring tests are #[ignore]d unless Verus is built with Singular (not installed here) |
| `integer_ring/mont_mul_1.mojo` | not comparable | Verus's integer_ring tests are #[ignore]d unless Verus is built with Singular (not installed here) |
| `integer_ring/mont_mul_2.mojo` | not comparable | Verus's integer_ring tests are #[ignore]d unless Verus is built with Singular (not installed here) |
| `integer_ring/mul_mod_noop.mojo` | not comparable | Verus's integer_ring tests are #[ignore]d unless Verus is built with Singular (not installed here) |
| `integer_ring/mul_mod_noop_fail_1.mojo` | not comparable | Verus's integer_ring tests are #[ignore]d unless Verus is built with Singular (not installed here) |
| `integer_ring/mul_mod_noop_fail_2.mojo` | not comparable | Verus's integer_ring tests are #[ignore]d unless Verus is built with Singular (not installed here) |
| `integer_ring/overflow_bad1_issue3181.mojo` | not comparable | Verus's integer_ring tests are #[ignore]d unless Verus is built with Singular (not installed here) |
| `integer_ring/overflow_bad2_issue3181.mojo` | not comparable | Verus's integer_ring tests are #[ignore]d unless Verus is built with Singular (not installed here) |
| `integer_ring/overflow_good_issue3181.mojo` | not comparable | Verus's integer_ring tests are #[ignore]d unless Verus is built with Singular (not installed here) |
| `integer_ring/reserved_keyword.mojo` | not comparable | Verus's integer_ring tests are #[ignore]d unless Verus is built with Singular (not installed here) |
| `integer_ring/simple_1.mojo` | not comparable | Verus's integer_ring tests are #[ignore]d unless Verus is built with Singular (not installed here) |
| `integer_ring/simple_2.mojo` | not comparable | Verus's integer_ring tests are #[ignore]d unless Verus is built with Singular (not installed here) |
| `integer_ring/simple_fail_1.mojo` | not comparable | Verus's integer_ring tests are #[ignore]d unless Verus is built with Singular (not installed here) |
| `integer_ring/simple_fail_2.mojo` | not comparable | Verus's integer_ring tests are #[ignore]d unless Verus is built with Singular (not installed here) |
| `integer_ring/type_fail.mojo` | not comparable | Verus's integer_ring tests are #[ignore]d unless Verus is built with Singular (not installed here) |
| `integer_ring/unary_minus_fail_1.mojo` | not comparable | Verus's integer_ring tests are #[ignore]d unless Verus is built with Singular (not installed here) |
| `integer_ring/unary_minus_ok.mojo` | not comparable | Verus's integer_ring tests are #[ignore]d unless Verus is built with Singular (not installed here) |
| `integer_ring/uninterpreted_function.mojo` | not comparable | Verus's integer_ring tests are #[ignore]d unless Verus is built with Singular (not installed here) |
| `integer_ring/warnings.mojo` | not comparable | Verus's integer_ring tests are #[ignore]d unless Verus is built with Singular (not installed here) |
| `integer_ring/wide_mul.mojo` | not comparable | Verus's integer_ring tests are #[ignore]d unless Verus is built with Singular (not installed here) |
| `integer_ring/wide_mul_fail.mojo` | not comparable | Verus's integer_ring tests are #[ignore]d unless Verus is built with Singular (not installed here) |
| `loops/for_loop2.mojo` | loop isolation | mojo2verus emits `loop_isolation(false)`: facts from before a loop stay visible inside and after it, so some proofs Verus rejects go through |
| `loops/loop_continue_no_break.mojo` | loop isolation | mojo2verus emits `loop_isolation(false)`: facts from before a loop stay visible inside and after it, so some proofs Verus rejects go through |
| `loops/while_to_loop_ensures.mojo` | while-to-loop | Verus turns a `while` with loop `ensures` into a `loop` and loses the negated condition; mojo2verus keeps the `while` |
| `loops_havoc/test_field_havocing0.mojo` | loop isolation | mojo2verus emits `loop_isolation(false)`: facts from before a loop stay visible inside and after it, so some proofs Verus rejects go through |
| `loops_no_spinoff/spinoff_attribute_fail.mojo` | loop isolation | mojo2verus emits `loop_isolation(false)`: facts from before a loop stay visible inside and after it, so some proofs Verus rejects go through |
| `overflow/bit_shift_overflow.mojo` | port semantics | Mojo `UInt` is always 64-bit; Verus also considers a 32-bit usize |
| `overflow/spec_bitshift_negative.mojo` | signed shift amounts | spec shifts by a signed amount are allowed (cast to u32, as the executable shifts do); Verus rejects them |
| `overflow/test_const_fail.mojo` | rejected earlier | the overflowing comptime constant is rejected at translation instead of reported as a verification failure |
| `return/test3_fails.mojo` | loop isolation | mojo2verus emits `loop_isolation(false)`: facts from before a loop stay visible inside and after it, so some proofs Verus rejects go through |
| `std/index_vec_out_of_bounds.mojo` | monomorphization | generic code is verified per instantiation; a generic function or default method that is never instantiated is never checked (and a failure is reported once per instance) |
| `std/index_vec_out_of_bounds2.mojo` | monomorphization | generic code is verified per instantiation; a generic function or default method that is never instantiated is never checked (and a failure is reported once per instance) |
| `std/index_vec_out_of_bounds3.mojo` | monomorphization | generic code is verified per instantiation; a generic function or default method that is never instantiated is never checked (and a failure is reported once per instance) |
| `summer_school/e20_pass_with_ints.mojo` | port semantics | Mojo `Int(u)` of a UInt64 wraps, unlike Verus's `u as int`, so the property is not provable for Mojo |
| `summer_school/e21_pass.mojo` | port semantics | Mojo `Int(u)` of a UInt64 wraps, unlike Verus's `u as int` |
| `traits/test_default7.mojo` | monomorphization | generic code is verified per instantiation; a generic function or default method that is never instantiated is never checked (and a failure is reported once per instance) |
| `traits/test_ill_formed_8.mojo` | impl requires | an impl may state its own `@requires`; with monomorphization every call checks the impl's own precondition, so this is sound; Verus rejects it as ill-formed |
| `traits/test_multiple.mojo` | monomorphization | generic code is verified per instantiation; a generic function or default method that is never instantiated is never checked (and a failure is reported once per instance) |
| `traits/test_termination_4_fail_1a.mojo` | error count | Verus stops checking a function after a termination failure |
| `traits/test_termination_4_fail_1c.mojo` | error count | Verus stops checking a function after a termination failure |
| `traits/test_termination_4_fail_2a.mojo` | error count | Verus stops checking a function after a termination failure |
| `traits/test_verify_5.mojo` | monomorphization | generic code is verified per instantiation; a generic function or default method that is never instantiated is never checked (and a failure is reported once per instance) |
| `triggers/test_arith_auto1.mojo` | trigger | Mojo `//` is a prelude spec function, which Verus accepts as a trigger term; Verus rejects the original's arithmetic trigger |
| `user_defined_type_invariants/array_of_structs.mojo` | @wf at boundaries | `@wf` invariants are checked at function boundaries (arguments, results, `mut` arguments at exit), not at each construction or field write; a violation is still caught at the next boundary (probed), so errors are counted at different places |
| `user_defined_type_invariants/get_assumption.mojo` | @wf at boundaries | `@wf` invariants are checked at function boundaries (arguments, results, `mut` arguments at exit), not at each construction or field write; a violation is still caught at the next boundary (probed), so errors are counted at different places |
| `user_defined_type_invariants/mut_ref_nested_calls.mojo` | @wf at boundaries | `@wf` invariants are checked at function boundaries (arguments, results, `mut` arguments at exit), not at each construction or field write; a violation is still caught at the next boundary (probed), so errors are counted at different places |
| `user_defined_type_invariants/mut_ref_tests.mojo` | @wf at boundaries | `@wf` invariants are checked at function boundaries (arguments, results, `mut` arguments at exit), not at each construction or field write; a violation is still caught at the next boundary (probed), so errors are counted at different places |
| `user_defined_type_invariants/struct_of_array.mojo` | @wf at boundaries | `@wf` invariants are checked at function boundaries (arguments, results, `mut` arguments at exit), not at each construction or field write; a violation is still caught at the next boundary (probed), so errors are counted at different places |
| `user_defined_type_invariants/test_ctors.mojo` | @wf at boundaries | `@wf` invariants are checked at function boundaries (arguments, results, `mut` arguments at exit), not at each construction or field write; a violation is still caught at the next boundary (probed), so errors are counted at different places |
| `user_defined_type_invariants/test_mut_nested_tup.mojo` | @wf at boundaries | `@wf` invariants are checked at function boundaries (arguments, results, `mut` arguments at exit), not at each construction or field write; a violation is still caught at the next boundary (probed), so errors are counted at different places |
| `user_defined_type_invariants/test_mut_ref_nested.mojo` | @wf at boundaries | `@wf` invariants are checked at function boundaries (arguments, results, `mut` arguments at exit), not at each construction or field write; a violation is still caught at the next boundary (probed), so errors are counted at different places |
| `user_defined_type_invariants/test_normal_var_assign_call.mojo` | @wf at boundaries | `@wf` invariants are checked at function boundaries (arguments, results, `mut` arguments at exit), not at each construction or field write; a violation is still caught at the next boundary (probed), so errors are counted at different places |
| `user_defined_type_invariants/test_normal_var_nested.mojo` | @wf at boundaries | `@wf` invariants are checked at function boundaries (arguments, results, `mut` arguments at exit), not at each construction or field write; a violation is still caught at the next boundary (probed), so errors are counted at different places |
| `user_defined_type_invariants/test_normal_var_nested_compound1.mojo` | @wf at boundaries | `@wf` invariants are checked at function boundaries (arguments, results, `mut` arguments at exit), not at each construction or field write; a violation is still caught at the next boundary (probed), so errors are counted at different places |
| `user_defined_type_invariants/test_normal_var_nested_compound2.mojo` | @wf at boundaries | `@wf` invariants are checked at function boundaries (arguments, results, `mut` arguments at exit), not at each construction or field write; a violation is still caught at the next boundary (probed), so errors are counted at different places |
| `user_defined_type_invariants/test_normal_var_nested_compound3.mojo` | @wf at boundaries | `@wf` invariants are checked at function boundaries (arguments, results, `mut` arguments at exit), not at each construction or field write; a violation is still caught at the next boundary (probed), so errors are counted at different places |
| `user_defined_type_invariants/test_normal_var_nested_compound4.mojo` | @wf at boundaries | `@wf` invariants are checked at function boundaries (arguments, results, `mut` arguments at exit), not at each construction or field write; a violation is still caught at the next boundary (probed), so errors are counted at different places |
| `user_defined_type_invariants/test_normal_var_nested_compound5.mojo` | @wf at boundaries | `@wf` invariants are checked at function boundaries (arguments, results, `mut` arguments at exit), not at each construction or field write; a violation is still caught at the next boundary (probed), so errors are counted at different places |
| `user_defined_type_invariants/test_normal_var_nested_compound6.mojo` | @wf at boundaries | `@wf` invariants are checked at function boundaries (arguments, results, `mut` arguments at exit), not at each construction or field write; a violation is still caught at the next boundary (probed), so errors are counted at different places |
| `user_defined_type_invariants/test_normal_var_whole_fail.mojo` | @wf at boundaries | `@wf` invariants are checked at function boundaries (arguments, results, `mut` arguments at exit), not at each construction or field write; a violation is still caught at the next boundary (probed), so errors are counted at different places |
| `user_defined_type_invariants/test_with_generics.mojo` | monomorphization | generic code is verified per instantiation; a generic function or default method that is never instantiated is never checked (and a failure is reported once per instance) |
| `user_defined_type_invariants/test_with_generics_and_traits.mojo` | monomorphization | generic code is verified per instantiation; a generic function or default method that is never instantiated is never checked (and a failure is reported once per instance) |
| `user_defined_type_invariants/type_inv_const_params.mojo` | @wf at boundaries | `@wf` invariants are checked at function boundaries (arguments, results, `mut` arguments at exit), not at each construction or field write; a violation is still caught at the next boundary (probed), so errors are counted at different places |
| `arrays/test_array_equality_uses_view.mojo` | monomorphization | the port's generic code is never instantiated, so mojo2verus reports it NOT VERIFIED instead of checking it (Verus checks generic code abstractly) |
| `assert_by_compute/default_impl_2_issue1406.mojo` | monomorphization | the port's generic code is never instantiated, so mojo2verus reports it NOT VERIFIED instead of checking it (Verus checks generic code abstractly) |
| `assert_by_compute/default_impl_compute_only_2_issue1406.mojo` | monomorphization | the port's generic code is never instantiated, so mojo2verus reports it NOT VERIFIED instead of checking it (Verus checks generic code abstractly) |
| `assert_by_compute/scope_const_generic_capture.mojo` | monomorphization | the port's generic code is never instantiated, so mojo2verus reports it NOT VERIFIED instead of checking it (Verus checks generic code abstractly) |
| `assert_by_compute/scope_const_generic_fallback.mojo` | monomorphization | the port's generic code is never instantiated, so mojo2verus reports it NOT VERIFIED instead of checking it (Verus checks generic code abstractly) |
| `assert_by_compute/scope_const_generic_forwarding.mojo` | monomorphization | the port's generic code is never instantiated, so mojo2verus reports it NOT VERIFIED instead of checking it (Verus checks generic code abstractly) |
| `assert_by_compute/type_args_issue1446.mojo` | monomorphization | the port's generic code is never instantiated, so mojo2verus reports it NOT VERIFIED instead of checking it (Verus checks generic code abstractly) |
| `dafny_axioms/set_axiom_01.mojo` | monomorphization | the port's generic code is never instantiated, so mojo2verus reports it NOT VERIFIED instead of checking it (Verus checks generic code abstractly) |
| `dafny_axioms/set_axiom_02.mojo` | monomorphization | the port's generic code is never instantiated, so mojo2verus reports it NOT VERIFIED instead of checking it (Verus checks generic code abstractly) |
| `dafny_axioms/set_axiom_03.mojo` | monomorphization | the port's generic code is never instantiated, so mojo2verus reports it NOT VERIFIED instead of checking it (Verus checks generic code abstractly) |
| `examples/guide__traits.mojo` | monomorphization | the port's generic code is never instantiated, so mojo2verus reports it NOT VERIFIED instead of checking it (Verus checks generic code abstractly) |
| `examples/syntax.mojo` | monomorphization | the port's generic code is never instantiated, so mojo2verus reports it NOT VERIFIED instead of checking it (Verus checks generic code abstractly) |
| `exec_closures/closure_depends_on_type_param.mojo` | monomorphization | the port's generic code is never instantiated, so mojo2verus reports it NOT VERIFIED instead of checking it (Verus checks generic code abstractly) |
| `expand_errors/unboxing_and_negation_issue788.mojo` | monomorphization | the port's generic code is never instantiated, so mojo2verus reports it NOT VERIFIED instead of checking it (Verus checks generic code abstractly) |
| `impl/test_resolve_self_ty.mojo` | monomorphization | the port's generic code is never instantiated, so mojo2verus reports it NOT VERIFIED instead of checking it (Verus checks generic code abstractly) |
| `regression/test_fn_with_ref_arguments.mojo` | monomorphization | the port's generic code is never instantiated, so mojo2verus reports it NOT VERIFIED instead of checking it (Verus checks generic code abstractly) |
| `regression/test_fn_with_ref_arguments_1.mojo` | monomorphization | the port's generic code is never instantiated, so mojo2verus reports it NOT VERIFIED instead of checking it (Verus checks generic code abstractly) |
| `sets/test_len.mojo` | monomorphization | the port's generic code is never instantiated, so mojo2verus reports it NOT VERIFIED instead of checking it (Verus checks generic code abstractly) |
| `sets/test_len_fails.mojo` | monomorphization | the port's generic code is never instantiated, so mojo2verus reports it NOT VERIFIED instead of checking it (Verus checks generic code abstractly) |
| `traits/test_default13.mojo` | monomorphization | the port's generic code is never instantiated, so mojo2verus reports it NOT VERIFIED instead of checking it (Verus checks generic code abstractly) |
| `traits/test_ok_where_clause.mojo` | monomorphization | the port's generic code is never instantiated, so mojo2verus reports it NOT VERIFIED instead of checking it (Verus checks generic code abstractly) |
| `traits/test_supported_3.mojo` | monomorphization | the port's generic code is never instantiated, so mojo2verus reports it NOT VERIFIED instead of checking it (Verus checks generic code abstractly) |
| `assert_by_compute/arch_specific_handling_2_test_regression_380.mojo` | port semantics | Mojo `UInt` is always 64-bit, so the property Verus cannot decide for an unknown `usize` width holds |
| `nested_items/test_verus_items_without_nested_spec.mojo` | spec twins | a pure nested function without `@ensures` exposes its body through its automatic spec version |
| `maps/map_contains.mojo` | map witnesses | Verus proves the property from `group_map_extra` broadcast lemmas about map witnesses; the Mojo port's Dict spec view does not expose those lemmas |
| `maps/map_insert_implies_contains.mojo` | map witnesses | Verus proves the property from `group_map_extra` broadcast lemmas about map witnesses; the Mojo port's Dict spec view does not expose those lemmas |
| `maps/map_overwrite.mojo` | map witnesses | Verus proves the property from `group_map_extra` broadcast lemmas about map witnesses; the Mojo port's Dict spec view does not expose those lemmas |
| `maps/set_choose_regression_408.mojo` | spec set finiteness | Verus's test states `m.finite()`; a `Set[nat]` spec parameter has no finiteness surface in the Mojo DSL, so `choose` cannot be shown inhabited from `len(m) > 0` |
| `arrays/array_equals_slice_ref.mojo` | monomorphization | the port's generic code is never instantiated, so mojo2verus reports it NOT VERIFIED instead of checking it (Verus checks generic code abstractly) |
| `arrays/test_array_to_slice__span.mojo` | monomorphization | the port's generic code is never instantiated, so mojo2verus reports it NOT VERIFIED instead of checking it (Verus checks generic code abstractly) |
| `arrays/test_slice_ref_equals_array.mojo` | monomorphization | the port's generic code is never instantiated, so mojo2verus reports it NOT VERIFIED instead of checking it (Verus checks generic code abstractly) |
| `slices/test1__span.mojo` | monomorphization | the two failing `ref t = x[0]` cases are in generic functions that are never instantiated, so they are not checked (5 of Verus's 7 errors) |
| `slices/test_slice_reverse__span.mojo` | Mojo bug | Mojo 1.2's `Span.reverse()` misorders spans whose length is 1 or 2 mod 4 (`tests/facts/p5b_span_reverse.mojo`), so the translator rejects it |
| `modes/loop_decreases_clause_spec_check.mojo` | spec twins | a pure executable function used in `decreases` is accepted through its automatic spec version, so the port fails the termination check instead of being rejected |
