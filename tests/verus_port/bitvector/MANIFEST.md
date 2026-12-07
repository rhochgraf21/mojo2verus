# bitvector.rs

89 cases: 68 ported (21 verdicts match), 21 not portable.

| case | status | reason / notes | verdict match |
|---|---|---|---|
| test1 | ported | expect ok, got translate failure; gap (missing feature): the `|` operator is not parsed at all (`unsupported: expression or_expr`) | no |
| test2 | ported | expect ok, got translate failure; gap (missing feature): bitwise ops `& ^ ~ << >>` in specs are rejected by the translator | no |
| test3 | ported | expect ok, got translate failure; gap (missing feature): the `|` operator is not parsed at all (`unsupported: expression or_expr`) | no |
| test4 | ported | expect ok, got translate failure; gap (missing feature): the `|` operator is not parsed at all (`unsupported: expression or_expr`) | no |
| test5 | ported | expect ok, got translate failure; gap (missing feature): bitwise ops `& ^ ~ << >>` in specs are rejected by the translator | no |
| test6 | ported | expect ok, got translate failure; gap (missing feature): bitwise ops `& ^ ~ << >>` in specs are rejected by the translator | no |
| test7 | ported | expect ok, got translate failure; gap (missing feature): bitwise ops `& ^ ~ << >>` in specs are rejected by the translator | no |
| test8 | ported | expect ok, got translate failure; gap (missing feature): bitwise ops `& ^ ~ << >>` in specs are rejected by the translator | no |
| test9 | ported | expect ok, got translate failure; gap (missing feature): the `|` operator is not parsed at all (`unsupported: expression or_expr`) | no |
| test1_fails | ported | expect fail 1, got translate failure; gap (missing feature): the `|` operator is not parsed at all (`unsupported: expression or_expr`) | no |
| test2_fails | ported | expect fail 1, got fail 1 | yes |
| test3_fails | ported | expect fail 1, got translate failure; gap (missing feature): bitwise ops `& ^ ~ << >>` in specs are rejected by the translator | no |
| test4_fails | ported | expect fail 1, got translate failure; gap (missing feature): bitwise ops `& ^ ~ << >>` in specs are rejected by the translator | no |
| test5_fails | ported | expect fail 1, got translate failure; gap (missing feature): bitwise ops `& ^ ~ << >>` in specs are rejected by the translator | no |
| test6_fails | ported | expect fail 1, got translate failure; gap (missing feature): bitwise ops `& ^ ~ << >>` in specs are rejected by the translator | no |
| test6_fails2 | ported | expect fail 1, got translate failure; gap (missing feature): bitwise ops `& ^ ~ << >>` in specs are rejected by the translator | no |
| test7_fails | ported | expect fail 1, got translate failure; gap (missing feature): bitwise ops `& ^ ~ << >>` in specs are rejected by the translator | no |
| test8_ok | ported | expect ok, got ok | yes |
| test10_fails | ported | expect fail 1, got translate failure; gap (missing feature): bitwise ops `& ^ ~ << >>` in specs are rejected by the translator | no |
| usize_in_by_bit_vector | ported | expect ok, got translate failure; gap (missing feature): bitwise ops `& ^ ~ << >>` in specs are rejected by the translator | no |
| const_usize_in_by_bit_vector | ported | expect ok, got ok | yes |
| not_supported_int_in_by_bit_vector | ported | expect reject, got rejected at verus | yes |
| not_supported_datatype_in_by_bit_vector | ported | expect reject, got rejected at verus | yes |
| const_int_in_by_bit_vector | ported | expect ok, got ok | yes |
| strslice_len_not_supported_in_by_bit_vector | not portable | vstd builtin `strslice_len` (Verus-internal) | n/a |
| float_to_bits_not_supported_in_by_bit_vector | not portable | `f32_to_bits`: floats are opaque to mojo2verus and not allowed in specs | n/a |
| real_to_int_not_supported_in_by_bit_vector | not portable | Verus `real` type has no Mojo counterpart | n/a |
| usize_cast_in_by_bit_vector | ported | expect ok, got ok | yes |
| bit_vector_with_usize_valid_expr | not portable | relies on Verus's architecture-agnostic `usize` (could be 32 or 64 bit); Mojo `UInt` is always 64-bit, so the expected failures differ | n/a |
| bit_vector_usize_as_32bit | not portable | `global size_of usize == 4`: Mojo has no 32-bit `UInt` | n/a |
| bit_vector_usize_as_64bit | ported | expect fail 4, got translate failure; gap (missing feature): bitwise ops `& ^ ~ << >>` in specs are rejected by the translator | no |
| test_casting_to_higher_width_issue386 | ported | expect fail 1, got verus failure; gap (translator bug): `ghost(UInt8(e))` is emitted as a ghost `int`, losing the width (Verus IntRange error in bit_vector) | no |
| test_bool_variable_issue369 | ported | expect ok, got translate failure; gap (missing feature): the `|` operator is not parsed at all (`unsupported: expression or_expr`) | no |
| test_issue415 | ported | expect ok, got translate failure; gap (missing feature): bitwise ops `& ^ ~ << >>` in specs are rejected by the translator | no |
| bitvector_in_decreases_by | not portable | `decreases ... via` / `#[verifier::decreases_by]` has no Mojo DSL counterpart | n/a |
| bitvector_ineq_different_bitwidth | ported | expect fail 1, got verus failure; gap (translator bug): `ghost(UInt8(e))` is emitted as a ghost `int`, losing the width (Verus IntRange error in bit_vector) | no |
| test_extreme_cases_arithmetic1 | ported | expect ok, got translate failure; gap (missing feature): bitwise ops `& ^ ~ << >>` in specs are rejected by the translator | no |
| test_extreme_cases_arithmetic2 | ported | expect ok, got translate failure; gap (missing feature): bitwise ops `& ^ ~ << >>` in specs are rejected by the translator | no |
| test_extreme_cases_arithmetic3 | ported | expect ok, got translate failure; gap (missing feature): bitwise ops `& ^ ~ << >>` in specs are rejected by the translator | no |
| test_extreme_cases_arithmetic4 | ported | expect ok, got translate failure; gap (missing feature): bitwise ops `& ^ ~ << >>` in specs are rejected by the translator | no |
| test_extreme_cases_arithmetic5 | ported | expect ok, got translate failure; gap (missing feature): bitwise ops `& ^ ~ << >>` in specs are rejected by the translator | no |
| test_extreme_cases_arithmetic6 | ported | expect ok, got translate failure; gap (missing feature): bitwise ops `& ^ ~ << >>` in specs are rejected by the translator | no |
| test_double_arch_ok | not portable | `usize::BITS` and architecture-parametric usize: Mojo `UInt` is fixed 64-bit | n/a |
| test_double_arch_fail32 | not portable | architecture-parametric usize check (`assert_fails_bv_32bit`) | n/a |
| test_double_arch_fail64 | not portable | architecture-parametric usize check (`assert_fails_bv_64bit`) | n/a |
| test_double_arch_fail_both | not portable | architecture-parametric usize check | n/a |
| test_double_arch_fail64_req_ens | not portable | architecture-parametric usize check; `proof fn ... by(bit_vector)` with `ensures false` | n/a |
| test_shl_signed_unsupported | ported | expect reject, got rejected at translate; verdict matches only because spec shifts are rejected wholesale (Verus rejects signed shift amounts specifically) | yes |
| test_shr_signed_unsupported | ported | expect reject, got rejected at translate; verdict matches only because spec shifts are rejected wholesale (Verus rejects signed shift amounts specifically) | yes |
| test_eq_ineq | ported | expect fail 2, got fail 2 | yes |
| test_eq_ineq2 | ported | expect fail 6, got translate failure; gap (missing feature): bitwise ops `& ^ ~ << >>` in specs are rejected by the translator | no |
| test_clipping_and_casting | ported | expect fail 6, got fail 6 | yes |
| test_or | ported | expect fail 3, got translate failure; gap (missing feature): the `|` operator is not parsed at all (`unsupported: expression or_expr`) | no |
| test_and | ported | expect fail 2, got translate failure; gap (missing feature): bitwise ops `& ^ ~ << >>` in specs are rejected by the translator | no |
| test_xor | ported | expect fail 3, got translate failure; gap (missing feature): the `|` operator is not parsed at all (`unsupported: expression or_expr`) | no |
| test_shl | ported | expect fail 4, got translate failure; gap (missing feature): bitwise ops `& ^ ~ << >>` in specs are rejected by the translator | no |
| test_shl_signed | ported | expect fail 4, got translate failure; gap (missing feature): bitwise ops `& ^ ~ << >>` in specs are rejected by the translator | no |
| test_shr | ported | expect fail 3, got translate failure; gap (missing feature): bitwise ops `& ^ ~ << >>` in specs are rejected by the translator | no |
| test_shr_signed | ported | expect fail 5, got translate failure; gap (missing feature): bitwise ops `& ^ ~ << >>` in specs are rejected by the translator | no |
| div_signed_euclidean | not portable | tests Verus's Euclidean `/` on negative divisors; Mojo `//` is floor division (no Euclidean operator) | n/a |
| div_signed_overflow | ported | expect ok, got ok; Euclidean and floor division agree on these operands | yes |
| div_mod_signed_properties | not portable | Euclidean `%` properties (`x % y >= 0` for y < 0) are false for Mojo's floor `%` | n/a |
| div0_underspecified | ported | expect fail 3, got fail 2; legitimate difference: mojo2verus's spec `//`/`%` by zero are defined (0, Mojo's runtime result), Verus leaves them unspecified (2 of 3 FAILS lines fail) | no |
| mod_signed_euclidean | not portable | Euclidean `%` on negative divisors; Mojo `%` is floor | n/a |
| mod0_underspecified | ported | expect fail 3, got ok; legitimate difference: mojo2verus's spec `//`/`%` by zero are defined (0, Mojo's runtime result), Verus leaves them unspecified (0 of 3 FAILS lines fail) | no |
| mod0_div0_consistency_no_simplify | not portable | Verus option `no-bv-simplify` has no counterpart | n/a |
| mod0_div0_consistency | ported | expect ok, got ok | yes |
| bitnot | ported | expect fail 2, got translate failure; gap (missing feature): bitwise ops `& ^ ~ << >>` in specs are rejected by the translator | no |
| bitnot_signed_without_bit_vector | ported | expect ok, got translate failure; gap (missing feature): bitwise ops `& ^ ~ << >>` in specs are rejected by the translator | no |
| test_by_equating_add | ported | expect ok, got ok | yes |
| test_by_equating_sub | ported | expect ok, got ok | yes |
| test_by_equating_mul | ported | expect ok, got ok | yes |
| test_by_equating_le | ported | expect ok, got ok | yes |
| test_by_equating_div | ported | expect ok, got ok; operands are non-negative, so Euclidean `/` = floor `//` | yes |
| test_by_equating_mod | ported | expect ok, got ok; operands are non-negative, so Euclidean `%` = floor `%` | yes |
| test_by_equating_shr | ported | expect ok, got translate failure; gap (missing feature): bitwise ops `& ^ ~ << >>` in specs are rejected by the translator | no |
| test_by_equating_shl | ported | expect ok, got translate failure; gap (missing feature): bitwise ops `& ^ ~ << >>` in specs are rejected by the translator | no |
| test_signed_and_unsigned | not portable | Euclidean signed `/` `%` sign rules; Mojo uses floor division | n/a |
| test_forall | ported | expect fail 1, got translate failure; gap (missing feature): bitwise ops `& ^ ~ << >>` in specs are rejected by the translator | no |
| test_let_binder | not portable | spec `{let z = y; ...}` block expressions have no Mojo counterpart | n/a |
| issue_2778_unique_temporary_ids | ported | expect ok, got verus failure; gap (translator bug): ghost reassignment inside `if` in a @proof function is emitted as `proof { }` blocks (Verus error); the ghosts are also widened to `int` (see G_GHOST) | no |
| test_normal_solver | ported | expect fail 5, got translate failure; gap (missing feature): the `|` operator is not parsed at all (`unsupported: expression or_expr`); `test_bounds(w: int)` is a @proof function (int params are ghost) | no |
| test_functions | ported | expect ok, got translate failure; gap (missing feature): the `|` operator is not parsed at all (`unsupported: expression or_expr`) | no |
| test_const_in_with_triggers | not portable | tests `#![trigger ...]` (WithTriggers) syntax; the DSL only has inline `trigger(e)` | n/a |
| test_dereference_mut_ref | ported | expect fail 1, got fail 1 | yes |
| test_dereference_mut_ref_2 | not portable | compares `&mut` references themselves (`x == y`); no Mojo counterpart | n/a |
| test_dereference_mut_ref_final_not_supported | not portable | `final(x)` prophecy has no Mojo counterpart | n/a |
| test_old_not_supported | ported | expect reject, got rejected at translate; rejected by the translator (`old` in bit_vector / bitwise spec), as Verus rejects it | yes |
| bad_assign_in_assert_by_bitvector_issue3035 | not portable | `assert ... by { assignment }` block: the DSL has no assert-by body | n/a |
