# results.rs

Ports of `verus/source/rust_verify_test/tests/results.rs`. 4 cases: 3 ported, 1 not portable; 3/3 ported verdicts match Verus.

| case | status | reason or notes | verdict match |
|---|---|---|---|
| test_result_views | not portable | generic `Result<T, E>` views / `deep_view` (Verus View machinery) | n/a |
| test_result | ported | Mojo has no Result type; `Result<i8, Err>` has distinct payload types, so it maps to `Variant[Int8, Err]` (`is Ok` -> `isa[Int8]()`, `unwrap()` -> `[Int8]`, `->Err_0` -> `[Err]`). | yes (ok) |
| test_result_fails | ported | Mojo has no Result type; `Result<int, Err>` -> `Variant[Int, Err]` (`is Ok` -> `isa[Int]()`). | yes (fail 2) |
| test_result_expect | ported | Mojo has no Result type; `Result<i8, Err>` has distinct payload types, so it maps to `Variant[Int8, Err]` (`is Ok` -> `isa[Int8]()`, `unwrap()` and `expect(msg)` -> `[Int8]`, `->Err_0` -> `[Err]`). | yes (ok) |
