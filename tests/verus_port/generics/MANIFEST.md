# generics.rs

Ports of `verus/source/rust_verify_test/tests/generics.rs`. 10 cases: 6 ported, 4 not portable; 1/6 ported verdicts match Verus.

| case | status | reason or notes | verdict match |
|---|---|---|---|
| const_generic | ported | `struct Array<A, const N: usize>([A; N])` (external_body) -> a Mojo struct with comptime parameters wrapping an `Array[A, N]`; the unused external_body `array_index` is omitted.; GAP (missing feature): `Array[Self.A, Self.N]` field with a struct parameter as size ("Array size must be a literal or a comptime constant"); with a plain `Self.A` field instead, the `@spec` method `return Self.N` fails with "unknown name `Self`" | no (expect fail 2, got translate failure) |
| const_generic_bool | ported | `struct S<A, const B: bool>(A)` (external_body) -> a Mojo struct with comptime parameters; the unused external_body `get` is omitted.; GAP (missing feature): `@spec` method reading a struct value parameter (`return Self.B`) -> "`B` needs a compile-time value" | no (expect fail 2, got translate failure) |
| const_generic_signed_values | ported | GAP (missing feature): `Int128.MIN` / `Int128.MAX` / `UInt128.MAX` (and the UInt128 max literal) as comptime arguments -> "not a supported comptime integer expression" | no (expect ok, got translate failure) |
| const_generic_signed_soundness | ported | GAP (translator bug): `def get[N: Int8]() -> Int8: return N` rejected as "returning Int from a function declared to return Int8" (value parameter typed as Int) | no (expect fail 2, got translate failure) |
| test_decorated_types | not portable | reference types `&u8` as type arguments | n/a |
| test_decorated_datatype_encodings | not portable | inline modules, reference types, `uninterp` spec fn | n/a |
| test_generic_primitive_has_type | not portable | external_body struct, `&'static [T]`, `final(x)` views | n/a |
| const_generics_int_ranges | ported | GAP (design: monomorphization): uninstantiated generic proof fns are never emitted, so the failing `test2[N: UInt8]` is not checked (ok instead of fail 1) | no (expect fail 1, got ok) |
| const_generics_broadcast | not portable | `broadcast proof fn` over a const generic | n/a |
| test_generic_trait_method_impl | ported |  | yes (ok) |
