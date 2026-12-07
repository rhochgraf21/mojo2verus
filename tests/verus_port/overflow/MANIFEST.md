# overflow.rs (24 cases: 18 ported, 6 not portable; 14/18 verdicts match)

| case | ported / not portable | reason or notes | verdict match |
|---|---|---|---|
| test_overflow_spec_pass | ported | ghost `j = add(j, 2)` -> `j = ghost(UInt64(j + 2))` in an exec def | yes |
| test_overflow_spec_fails_1 | ported | same in a `@proof def` | NO: translator emits `proof { j = ...; }` inside a proof fn, Verus rejects (bug) |
| test_overflow_fails_1 | ported | | yes |
| test_overflow_spec_fails_2 | ported | | yes |
| test_overflow_fails_2 | ported | | yes |
| test_divide_by_zero | ported | Rust `/` on u8 -> `//` | yes |
| test_const_ok | ported | `comptime C: UInt8 = 254 + 1` | yes |
| test_const_fail | ported | `comptime C: UInt8 = 255 + 1` | NO: translator rejects ("comptime value 256 does not fit in UInt8") instead of a verification failure; sound, but a different verdict (reject vs fail 1) |
| test_static_fail | not portable | `exec static` (Mojo has no statics) | - |
| test_literal_out_of_range | not portable | rustc typed-literal const evaluation (`256 - 1` as u8); Mojo's comptime IntLiteral arithmetic is arbitrary-precision | - |
| test_overflow_fails_usize | ported | usize -> UInt | yes |
| test_overflow_ensures_pass | ported | | yes |
| underflow | ported | | yes |
| bit_shift_overflow | ported | `usize::BITS` -> 64 | NO (expected, semantic): got fail 4; `x << 32` on usize fails in Verus because usize may be 32-bit, Mojo's UInt is 64-bit |
| bit_shift_width_mismatch | not portable | `u16 << u32` (Mojo shifts need same-typed operands) | - |
| bit_shift_width_mismatch_signed | not portable | `u16 << i32` mixed types | - |
| bit_shift_unsigned_shift_signed | not portable | `u16 << i16` mixed types | - |
| bit_shift_underflow | ported | `Int16 << Int16(-1)`; Verus reports it as the verification error "possible bit shift underflow/overflow", so expect `fail 1` | yes |
| bit_shift_overflow_arch32 | not portable | `global size_of usize == 4`; Mojo's UInt is 64-bit | - |
| bit_shift_overflow_arch64 | ported | | yes |
| spec_bitshift_defined_for_larger_ints | ported | `prove(UInt8(1) >> UInt8(20) == UInt8(0), by=bit_vector)` | NO: "`>>` in a spec (use prove(..., by=bit_vector) on exec values)" — shifts of literals/spec values in bit_vector asserts unsupported (missing feature) |
| spec_bitshift_negative | ported | | yes (rejected at translate) |
| nonlinear_ops_dont_overflow_unsigned | ported | `as nat`/`as int` implicit; `/` -> `//` | yes |
| arith_bounds_asserted_and_assumed | ported | | yes |
