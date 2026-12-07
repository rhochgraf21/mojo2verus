# structural.rs

Ports of `verus/source/rust_verify_test/tests/structural.rs`. 10 cases: 3 ported, 7 not portable; 2/3 ported verdicts match Verus.

| case | status | reason or notes | verdict match |
|---|---|---|---|
| test_structural_eq | ported | Rust `enum Vehicle { Car(Car), Train(bool) }` has distinct payload types: `Variant[Car, Bool]`. | yes (fail 1) |
| test_not_structural_generic | not portable | Rust `Structural` derive / `PartialEq` impl machinery (VIR error about a non-structural field type) | n/a |
| test_not_structural_fields | not portable | Rust trait-bound error from `#[derive(Structural)]` | n/a |
| test_structural_ghost_field | not portable | ghost fields | n/a |
| test_structural_spoofed_derived_partial_eq | not portable | Rust `#[automatically_derived]` / `PartialEqSpecImpl` machinery | n/a |
| test_structural_enum_with_values | not portable | Rust enum discriminant values with `derive(Structural)` (declaration-only Rust feature test) | n/a |
| test_result_is_structural | not portable | `Result<u32, u32>`: Mojo has no Result, and `Variant[UInt32, UInt32]` repeats a member type | n/a |
| test_tuple_is_structural | ported | `T: PartialEq + Structural` -> `T: Equatable`; Rust's `(u32, bool)` -> Mojo `Tuple[UInt32, Bool]`. | yes (ok) |
| test_array_is_structural | ported | `T: PartialEq + Structural` -> `T: Equatable`; Rust's `[u32; 3]` -> Mojo `Array[UInt32, 3]`.; GAP (missing feature): exec `==` on `Array[UInt32, 3]` rejected by the translator (Mojo accepts it) | no (expect ok, got translate failure) |
| test_structural_trait_bound | not portable | `View`/`Structural` trait bounds, lifetimes and `Option<&Value>` references | n/a |
