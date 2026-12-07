# consts.rs (59 cases: 10 ported, 49 not portable; 6/10 verdicts match)

Mojo has `comptime` values but no statics, exec consts with ensures/bodies, or Verus const modes.

| case | ported / not portable | reason or notes | verdict match |
|---|---|---|---|
| test_const_eval1 | not portable | `#[repr(u8)]` C-like enum with discriminants | - |
| test_generic_const_eval2 | ported | `[u8; S]` -> `Array[UInt8, S]` | yes |
| test1 | not portable | `exec const E: u64 ensures E == 2 { ... }` (exec const with ensures and a body) and `const fn` | - |
| test1_fails1 | ported | `spec const S` -> zero-argument `@spec def S()` | yes |
| test1_fails2 | ported | cyclic comptime values | yes (rejected by mojo build) |
| test1_fails_const_fn | not portable | `const fn` calling non-const fn (rustc const check) | - |
| test1_fails3 | ported | cyclic zero-argument spec fns | yes (rejected by Verus: recursion without decreases) |
| test1_fails4 | not portable | Rust typing of spec const u64 vs int const | - |
| test1_fails5 | not portable | Verus mode check of `const fn` calls in consts | - |
| test1_fails6 | not portable | `exec const` body calling a `const fn` | - |
| test1_fails7 | not portable | mode check: exec const read in proof block | - |
| test1_fails8 | not portable | mode check: exec const read in proof fn | - |
| test1_fails9 | ported | spec const read from exec code | yes (rejected by mojo build: the erased spec fn is unknown) |
| test_used_as_spec | not portable | `when_used_as_spec` | - |
| test_use_const_twice | not portable | external_body struct/const fn | - |
| static_mut_unsupported | ported | module-level `var x: UInt64 = 0` | yes (rejected by mojo build) |
| test_use_static_twice | not portable | statics, references | - |
| spec_dual_mode_unsupported | not portable | static mode attribute | - |
| reference_static_from_proof_unsupported | not portable | statics | - |
| reference_static_from_spec_unsupported | not portable | statics | - |
| reference_static_from_dual_mode_const_unsupported | not portable | statics | - |
| reference_static_from_proof_block_double_move | not portable | statics, tracked | - |
| statics_get_type_invariants | not portable | statics | - |
| statics_recurse2 | not portable | statics with ensures | - |
| const_recurse2 | not portable | exec const with ensures and proof blocks | - |
| return_static_lifetime | not portable | `&'static` reference | - |
| pub_exec_const | not portable | `const fn` + `exec const` | - |
| statics_atomics | not portable | atomics | - |
| statics_ens_ordering | not portable | exec static with ensures | - |
| arrays | ported | `const MyArray: [u32; 3]` -> `comptime MyArray: Array[UInt32, 3] = [1, 2, 3]` (exec read needs Mojo's `materialize`) | NO: "not a supported comptime integer expression" — comptime values of non-integer type unsupported (missing feature) |
| arrays_reference | not portable | `&'static [u32; 3]` | - |
| array_out_of_bounds | ported | as arrays | NO: same comptime array gap |
| array_incorrect_value | ported | as arrays | NO: same comptime array gap |
| exec_const_body_with_proof_assert | not portable | exec const with ensures and body | - |
| exec_const_body_with_proof_call | not portable | exec const with proof block | - |
| allow_external_body_const_regression_1322 | not portable | `#[ignore]`d | - |
| allow_external_body_const_regression_1322_1 | not portable | external/external_body attributes | - |
| allow_external_body_const_regression_1322_2 | not portable | `#[ignore]`d | - |
| assoc_const | not portable | associated `exec const` with ensures | - |
| assoc_const_fn | not portable | `exec const R` initialized by a `const fn` method | - |
| assoc_const_struct | ported | struct member `comptime BAR = Foo()`, `materialize[Foo.BAR]()` | NO: same comptime non-integer value gap |
| static_cross_modules_issue1810 | not portable | exec static across modules | - |
| const_with_ensures_issue2175 | not portable | `verus_spec` attribute | - |
| assoc_const_impl_type_param_issue2659 | not portable | generic enum `Maybe<T>` in a generic associated const | - |
| assoc_const_impl_type_param_fails_issue2659 | not portable | same | - |
| assoc_const_impl_type_param_bounded_issue2659 | not portable | trait with spec fn bound | - |
| assoc_const_impl_type_param_assoc_type_issue2659 | not portable | associated types | - |
| exec_attr_spec_const_issue3147 | not portable | mode attributes | - |
| conflicting_const_attrs_without_verus_issue3147 | not portable | mode attributes | - |
| array_length_ghost_const | not portable | ghost erasure vs Rust const evaluator (`size_of_val`) | - |
| const_generic_ghost_const | not portable | same | - |
| const_default_ghost_const | not portable | same | - |
| discriminant_ghost_const | not portable | same | - |
| array_length_ghost_proof | not portable | `const proof fn` | - |
| array_length_ghost_associated_const | not portable | spec associated const vs trait const | - |
| array_length_external_exec_const | not portable | `assume_specification` on consts | - |
| array_length_ghost_const_in_exec_const | not portable | ghost erasure | - |
| array_length_arithmetic_not_verified | not portable | `assume_specification` on consts | - |
| array_length_external_body_signature | not portable | ghost erasure in signature | - |
