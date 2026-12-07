# float.rs

28 cases: 9 ported (7 verdicts match), 19 not portable.

| case | status | reason / notes | verdict match |
|---|---|---|---|
| f32_basics | not portable | float specs (`add_spec`, `is_lt`, `f32_to_bits`, `is_finite_spec`): floats are opaque, not allowed in specs | n/a |
| int_to_f64_cast | not portable | vstd `float_cast_spec`: no float specs in mojo2verus | n/a |
| int_to_f32_cast | not portable | vstd `float_cast_spec` | n/a |
| f64_to_int_cast | not portable | vstd `float_cast_spec` (and `Int(float)` is rejected) | n/a |
| f32_to_int_cast | not portable | vstd `float_cast_spec` | n/a |
| float_to_float_cast | not portable | vstd `float_cast_spec` | n/a |
| cast_nondeterministic_fail | ported | expect fail 1, got fail 1; fails for a different reason: Verus models casts as nondeterministic, mojo2verus treats float `==` as opaque | yes |
| cast_same_float_identity | ported | expect ok, got verus failure; legitimate difference: Verus's spec `==` on floats is bit-pattern equality, Mojo's `==` is IEEE (false for NaN) and opaque to proofs, so `assert f == g` is unprovable | no |
| pointer_sized_float_cast | not portable | vstd `float_cast_spec` | n/a |
| cast_int_to_f16_unsupported | ported | expect reject, got rejected at translate | yes |
| cast_f16_to_int_unsupported | ported | expect reject, got rejected at translate | yes |
| cast_f16_to_f64_unsupported | ported | expect reject, got rejected at translate | yes |
| pointer_sized_float_ieee | not portable | float values in bit_vector specs | n/a |
| pointer_sized_float_ieee_64 | not portable | float values in bit_vector specs; `global size_of usize` | n/a |
| float_to_usize_arch_split_fail | not portable | float values in bit_vector specs; architecture-parametric usize | n/a |
| f32_ieee | not portable | float values and `real` in bit_vector specs | n/a |
| float_cast_target_type_github3136 | not portable | float-to-int casts in bit_vector specs, `by(compute)` | n/a |
| f32_neg | ported | expect reject, got ok; legitimate difference: Verus rejects float negation, mojo2verus supports it (opaque) | no |
| f32_ops | ported | expect fail 10, got fail 10; partial port (determinism half); the `*_ensures` half needs float specs | yes |
| f64_ops | ported | expect fail 10, got fail 10; partial port (determinism half); the `*_ensures` half needs float specs | yes |
| f32_assign_ops | ported | expect fail 4, got fail 4; partial port (determinism half); the `*_ensures` half needs float specs | yes |
| f32_assign_ops_ordering | not portable | Rust block expressions `*({ z = 1; &mut a }) += ...` (evaluation order of places); Mojo has no block expressions | n/a |
| bitvector_float_eq_bit_patterns | not portable | spec float literals (`spec_literal_decimal`, NaN payloads, `ieee_eq`) | n/a |
| bitvector_float_eq_bit_patterns_fail | not portable | spec float literals and NaN bit patterns | n/a |
| ieee_ops_width_github3073 | not portable | `to_bits_spec`, `ieee_add`, `ieee_is_nan`: float specs | n/a |
| ieee_ops_width_mixed_bv_github3073 | not portable | `ieee_is_normal` float specs | n/a |
| ieee_unary_op_generic_operand | not portable | vstd `IeeeFloat` trait (Verus error message) | n/a |
| ieee_binary_op_generic_operand | not portable | vstd `IeeeFloat` trait (Verus error message) | n/a |
