# assert_by_compute.rs

81 cases: 44 ported, 37 not portable; 19/44 ported verdicts match Verus (none for a real
reason: the reject matches come from `by=compute` being rejected, the ok matches are vacuous uninstantiated generics).

`assert(e) by (compute)` / `by (compute_only)` have no DSL counterpart; portable cases are written as
`prove(e, by=compute)` / `prove(e, by=compute_only)` (the obvious DSL extension). GAP (missing feature): every such
port that is emitted is rejected at translation ("prove(..., by=) takes nonlinear, bit_vector, or a lemma call").
Verus's `assert_vir_error_msg` outcomes ("failed to simplify down to true", "expression simplifies to false",
"assertion failed" for a compute VIR error) are recorded as `reject`. Additional gaps seen when the ports are run
with plain `prove(e)` instead (outside the port set) are noted per case.

| case | status | reason / notes | verdict match |
|---|---|---|---|
| bit_vectors | ported | Rust `!` -> `~`; consts -> module `comptime`; `sub(0i32,1)` -> `Int32(-1)` | no (expect ok, got translate failure) |
| arith | ported | Euclidean `/`/`%` lines with negative divisors omitted (DSL `//` floors; they agree for positive divisors) | no (expect ok, got translate failure) |
| if_then_else | ported |  | no (expect ok, got translate failure) |
| if_equality_branches_agree | ported |  | no (expect ok, got translate failure) |
| if_equality_compute_only_then_matches | ported | matches only because `by=compute` itself is rejected | yes (expect reject, got rejected at translate) |
| quantifier_kind_inequality_compute_only | ported | matches only because `by=compute` itself is rejected | yes (expect reject, got rejected at translate) |
| quantifier_body_inequality_compute_only | ported | matches only because `by=compute` itself is rejected | yes (expect reject, got rejected at translate) |
| quantifier_exists_body_inequality_compute_only | ported | matches only because `by=compute` itself is rejected | yes (expect reject, got rejected at translate) |
| lets | not portable | block expressions `assert({ let x = ..; e })` are the subject (the interpreter's let handling); Mojo has no block expressions | n/a |
| lets_bad | not portable | shadowing `let x` twice inside one block expression | n/a |
| datatype | not portable | `match` expressions on `Option` literals inside an assert (Mojo `match` is a statement) | n/a |
| enum_variant_checked_on_field_access | ported | `enum E { A(int), B(u8) }` -> `Variant[Int, UInt8]`; also GAP: `E(Int(300))` in a proof rejected ("int is not a member of Variant[Int, UInt8]"); matches only because `by=compute` itself is rejected | yes (expect reject, got rejected at translate) |
| tuples | ported | also GAP (bug): spec fn returning a tuple literal of fixed-width elements emits `(42int, ..)` against `(u32, ..)` (rustc E0308) | no (expect ok, got translate failure) |
| structs | ported | block-expression `let e1 = ..` -> a ghost local | no (expect ok, got translate failure) |
| ctor_field_order | ported | `S { b: 2, a: 1 }` -> keyword args; matches only because `by=compute` itself is rejected | yes (expect reject, got rejected at translate) |
| closures | not portable | closure literals applied in specs (`(|x: int| x + 1)(5)`) and `spec_fn` arguments | n/a |
| closures_fail | not portable | unapplied closure literal passed as a `spec_fn` (interpreter restriction) | n/a |
| choose_spec_function_arguments | ported | matches only because `by=compute` itself is rejected | yes (expect reject, got rejected at translate) |
| residual_call_lambda_spec_function_arguments | not portable | `spec_fn(int) -> int` parameters and closure-literal arguments | n/a |
| choose_const_generic_spec_function_arguments | not portable | uninstantiated const-generic proof fn whose only content is the compute step (a port would be vacuous); `M as int` of a const generic | n/a |
| residual_call_lambda_argument_inequality | not portable | `spec_fn(int) -> int` parameter | n/a |
| symbolic_spec_function_arguments | not portable | `spec_fn(int) -> int` parameters | n/a |
| choose_different_predicates_compute_only | not portable | `choose|x: U| #![trigger p(x)] true`: a trigger on a term that does not occur in the body (DSL triggers mark body terms) | n/a |
| fn_calls_good | ported | block-expression lets -> ghost locals | no (expect ok, got translate failure) |
| fn_calls_bad1 | ported | matches only because `by=compute` itself is rejected | yes (expect reject, got rejected at translate) |
| fn_calls_bad2 | ported | matches only because `by=compute` itself is rejected | yes (expect reject, got rejected at translate) |
| fn_calls_bad3 | not portable | inline modules and `closed` spec fn privacy (`mostly_private::f()`) | n/a |
| sequences | not portable | spec `Seq` operations (`Seq::empty()`, `push`, `last`, `update`, `add`, `Seq::new` with closures, `=~=`) have no DSL counterpart | n/a |
| sequence_add_operand_order | not portable | spec `Seq` literal concatenation (`s + seq![1int]`); the expectation is a warning count | n/a |
| sequence_add_operand_order_false | not portable | spec `Seq` literal concatenation | n/a |
| mut_ref_and_ghost | ported | `*old(a)` in requires -> `a` (the DSL forbids `old` in requires) | no (expect ok, got translate failure) |
| arch_specific_handling_1_test_regression_380 | ported | `usize` -> `UInt`; mojo2verus fixes `UInt` at 64 bits whereas Verus leaves `usize` 32-or-64 (legitimate difference); matches only because `by=compute` itself is rejected | yes (expect reject, got rejected at translate) |
| arch_specific_handling_2_test_regression_380 | ported | as above; with a fixed 64-bit `UInt` this assert would be TRUE (legitimate semantic difference; Verus cannot decide it); matches only because `by=compute` itself is rejected | yes (expect reject, got rejected at translate) |
| arch_specific_handling_3_test_regression_380 | ported | `usize` -> `UInt` | no (expect ok, got translate failure) |
| partially_simplified_boxed_sequence_699 | not portable | spec `Seq` literal (`seq![..]`) with `filter` and `=~=` | n/a |
| shift_regression_928_1 | ported |  | no (expect fail 1, got translate failure) |
| shift_regression_928_2 | not portable | `usize::BITS` in a spec | n/a |
| char_casting | not portable | `int as char` / `char as u8` casts in specs (Mojo `Codepoint` has no spec casts) | n/a |
| const_generics | ported | `[u8; N]` -> `Array[UInt8, N]` (size param `N: Int`); also GAP: `Array` size from a comptime param rejected ("Array size must be a literal or a comptime constant") | no (expect ok, got translate failure) |
| array_literals | not portable | array literals in specs (`[41u32, 42][1]`) and a `const` array | n/a |
| array_closure_elements_github3072 | not portable | arrays of `spec_fn` closures | n/a |
| array_incompletely_resolved | not portable | `const` array indexed in a spec | n/a |
| range_all_simple | not portable | `vstd::compute::RangeAll::all_spec` with a closure | n/a |
| range_all_complex | not portable | `all_spec` over a range with closures, `u64_leading_zeros`, `global size_of usize` | n/a |
| default_impl_1_issue1406 | ported |  | no (expect fail 1, got translate failure) |
| default_impl_2_issue1406 | ported | GAP (design: monomorphization): uninstantiated generic `test3[T: Tr]` is never emitted, so neither the failing assert nor the unsupported `by=compute` is looked at | no (expect fail 1, got ok) |
| default_impl_compute_only_1_issue1406 | ported | matches only because `by=compute` itself is rejected | yes (expect reject, got rejected at translate) |
| default_impl_compute_only_2_issue1406 | ported | same monomorphization gap: uninstantiated generic accepted without any check | no (expect reject, got ok) |
| type_args_issue1446 | ported | same monomorphization gap: uninstantiated generic `test[A, B]` never checked | no (expect fail 1, got ok) |
| const_in_another_module | ported | modules dropped | no (expect ok, got translate failure) |
| depth_tracking_infinite_recursion | ported | Verus's single error is the interpreter's recursion-depth error, recorded as reject; matches only because `by=compute` itself is rejected | yes (expect reject, got rejected at translate) |
| depth_tracking_deep_but_finite | ported |  | no (expect ok, got translate failure) |
| test_implies | ported |  | no (expect ok, got translate failure) |
| test_distinguishes_old_compute | ported | matches only because `by=compute` itself is rejected | yes (expect reject, got rejected at translate) |
| test_distinguishes_old_compute_only | ported | matches only because `by=compute` itself is rejected | yes (expect reject, got rejected at translate) |
| has_resolved_compute_only_github3164 | not portable | `has_resolved` (Verus prophecy/resolution predicate) | n/a |
| seq_new_len_overflow_issue2177 | not portable | `Seq::new` with a closure | n/a |
| uninterp_fn_type_args_differ_github2766 | not portable | `vstd::layout::size_of` and `broadcast use` | n/a |
| uninterp_fn_type_args_differ_by_decoration | not portable | `size_of::<&u8>()` (reference types) | n/a |
| uninterp_type_args_match | not portable | explicit type arguments of reference type (`f::<&u8, bool>`), struct equality against `&S {..}` | n/a |
| memoized_fn_type_args_differ | not portable | `#[verifier::memoize]` | n/a |
| float_cast_target_types_differ_github3136 | ported | floats are opaque in mojo2verus (floats rejected in @proof regardless); matches only because `by=compute` itself is rejected | yes (expect reject, got rejected at translate) |
| float_cast_target_types_match | ported | floats in @proof functions rejected (legitimate: no float reasoning) | no (expect ok, got translate failure) |
| scope_quantifier_equality_after_unfold | ported |  | no (expect ok, got translate failure) |
| scope_nested_quantifier_equality_after_unfold | ported |  | no (expect ok, got translate failure) |
| scope_quantifier_equality_free_capture | ported | matches only because `by=compute` itself is rejected | yes (expect reject, got rejected at translate) |
| scope_quantifier_equality_memoized_free_vars | not portable | `#[verifier::memoize]` | n/a |
| scope_quantifier_capture | ported |  | no (expect fail 1, got translate failure) |
| scope_closure_capture | not portable | `spec_fn` parameter with a closure literal | n/a |
| const_generic_signed_boundaries | ported | also GAP: `h[-1]()` rejected ("not a supported comptime integer expression") | no (expect ok, got translate failure) |
| const_generic_recursive_arch_range | not portable | `arch_word_bits()` and `#[cfg(target_pointer_width)]` | n/a |
| scope_const_generic_capture | ported | same monomorphization gap: uninstantiated `test[N: UInt64]` never checked | no (expect reject, got ok) |
| scope_const_generic_fallback | ported | vacuous: uninstantiated `test[N: UInt64]` is never checked | yes (expect ok, got ok) |
| scope_closure_lexical_capture | not portable | `spec_fn` parameter with a closure literal | n/a |
| scope_const_generic_forwarding | ported | vacuous: uninstantiated `test[N: UInt64]` is never checked | yes (expect ok, got ok) |
| scope_const_generic_closure_capture | not portable | `spec_fn()` parameter with a closure literal | n/a |
| scope_quantifier_lexical_capture | ported |  | no (expect ok, got translate failure) |
| when_not_unfolded_regression_3135 | not portable | `decreases .. when ..` | n/a |
| when_unsatisfied_compute_only_regression_3135 | not portable | `decreases .. when ..` | n/a |
| when_unsatisfied_bit_vector_regression_3135 | not portable | `decreases .. when ..` | n/a |
| when_satisfied_unfolded | not portable | `decreases .. when ..` | n/a |
