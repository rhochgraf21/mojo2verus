# integers.rs (42 cases: 13 ported, 29 not portable; 13/13 verdicts match)

Conventions: proof-fn `let`s -> `ghost(...)` locals (type annotations dropped where the type is inferred;
spec arithmetic is mathematical so `as int`/`as nat` disappear); `e as u8` / vstd `add(a, b)` on u8 -> `UInt8(e)`.

| case | ported / not portable | reason or notes | verdict match |
|---|---|---|---|
| test1 | ported | (earlier port) | yes |
| test1_fails | ported | (earlier port) | yes |
| test2_fails | ported | `(256 as int) as u8` -> `UInt8(256)` | yes |
| test3_fails | ported | `i / 2` -> `i // 2` (same for positive divisor) | yes |
| test_chained | ported | chained comparisons | yes |
| test_chained1 | ported | chained `==` | yes |
| test4 | ported | ghost locals | yes |
| test4_fails | not portable | typed literal `300` for a u8 is out of range in Verus; Mojo's `UInt8(300)` is a wrapping conversion, no typed-literal counterpart | - |
| test5_fails | not portable | Rust typing (`int` vs u64 mismatch); Mojo specs coerce integers implicitly | - |
| test6_fails | not portable | Rust typing, as test5_fails | - |
| test7_fails | not portable | Rust typing (`nat` vs `int`) | - |
| test8_fails | ported | comparison of differing integer types | yes |
| test9_fails | ported | | yes |
| test_literals | ported | `255u8` -> `UInt8(255)` | yes |
| test_literals_fails1 | not portable | relies on vstd `add`/`sub` being unspecified on overflow; Mojo's `UInt8(...)` wraps exactly, so `0 == UInt8(UInt8(0 - 1) + 1)` holds | - |
| test_literals_fails2 | not portable | typed-literal range check (`256u8`) | - |
| test_literals_fails3 | not portable | typed-literal range check | - |
| test_literals_fails4 | not portable | typed-literal range check | - |
| test_literals_fails5 | not portable | typed-literal range check | - |
| test_literals_fails6 | not portable | typed-literal range check | - |
| test_step | not portable | vstd `Step` trait specs, spec closures | - |
| test_integer_trait_regression_979_1 | not portable | Verus `Integer` trait, generic trait impls | - |
| test_integer_trait_regression_979_2 | not portable | `spec(checked)` recommends warnings | - |
| test_integer_trait_1 | not portable | generic spec fn over the `Integer` trait | - |
| test_integer_trait_2 | not portable | `Integer` trait | - |
| test_integer_trait_inline | not portable | `#[verifier::inline]`, `Integer` trait | - |
| test_integer_trait_3 | not portable | casts from a generic `Integer` | - |
| test_integer_trait_sealed_1 | not portable | sealed trait impl | - |
| test_integer_trait_sealed_2 | not portable | sealed trait impl | - |
| test_spec_const | ported | `spec const` -> zero-argument `@spec def`; add/mul/sub on int -> operators | yes |
| nat_int_cast_in_exec_code | ported | `var x: nat = u` in exec code | yes (rejected by mojo build: `nat` unknown) |
| test_bool_to_int | ported | `b as usize` -> `UInt(b)`, `b as int` -> `Int(b)` | yes |
| test_enum_to_int | not portable | C-like enum discriminant casts (no Mojo enums) | - |
| test_enum_to_int_overflow | not portable | enum discriminants | - |
| test_zero_size_enum_to_int | not portable | empty enum | - |
| test_enum_to_int_non_empty_fields1 | not portable | enum casts | - |
| test_enum_to_int_non_empty_fields2 | not portable | enum casts | - |
| test_enum_to_int_proof | not portable | tracked enum cast | - |
| test_enums_with_signed_representations_issue2767 | not portable | `#[repr(i8)]` enums | - |
| test_enums_with_unsigned_representations | not portable | `#[repr(u8)]` enums | - |
| test_enums_with_overflow | not portable | enum discriminant overflow | - |
| test_enums_with_arch_dependent | not portable | enum discriminants, usize width | - |
