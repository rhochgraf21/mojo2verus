# option.rs

Ports of `verus/source/rust_verify_test/tests/option.rs`. 10 cases: 2 ported, 8 not portable; 0/2 ported verdicts match Verus.

| case | status | reason or notes | verdict match |
|---|---|---|---|
| test_unwrap_expect | ported | `unwrap()` and `expect(msg)` both map to `.value()` (Mojo's Optional has no `expect`).; GAP (missing feature): `Optional[Int8](x)` / `Optional[Int8](None)` constructor not accepted in ghost/proof code (`Optional[Int8](int)`); `Optional[T](None)` also rejected in exec code ("`None` needs an Optional context") | no (expect ok, got translate failure) |
| test_ok_or_else | not portable | `Result` (no Mojo counterpart) and closures with specs passed to `ok_or_else` | n/a |
| test_unwrap_or_default | ported | `unwrap_or_default()` -> `or_else(UInt32())` (`UInt32()` is the default value, 0).; GAP (missing feature): `UInt32()` default constructor rejected ("UInt32() takes one argument") | no (expect ok, got translate failure) |
| test_and_then | not portable | Mojo's Optional has no `and_then`; closures with requires/ensures | n/a |
| test_cloned | not portable | `Option<&u32>` (references inside Optional) | n/a |
| test_copied | not portable | `Option<&u32>` (references inside Optional) | n/a |
| test_unwrap_or_else | not portable | Mojo's Optional has no `unwrap_or_else` taking a closure | n/a |
| test_bool_then | not portable | Rust `bool::then` with spec'd closures | n/a |
| test_bool_then_requires_not_satisfied | not portable | Rust `bool::then` with spec'd closures | n/a |
| test_bool_then_vacuous_closure | not portable | Rust `bool::then` with spec'd closures | n/a |
