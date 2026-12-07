# choose.rs

All ports write `choose|i: T| P` as `choose(T, lambda i: P)` (mirroring `forall`/`exists`), bound with
`var x = ghost(choose(...))`; tuple chooses (`choose|i, j| ...`, `choose_tuple`) use a multi-binder lambda
and `[0]`/`[1]`. mojo2verus has no `choose`: every port is rejected with "unknown function `choose`".

| case | status | reason / notes | verdict match |
|---|---|---|---|
| test1 | ported | | **no** (missing `choose`) |
| test1_fails1 | ported | | **no** (missing `choose`) |
| test1_fails2 | ported | | **no** (missing `choose`) |
| test1_fails3 | ported | | **no** (missing `choose`) |
| test_refine | ported | | **no** (missing `choose`) |
| test_refine_fail1 | ported | | **no** (missing `choose`) |
| test_refine2 | ported | | **no** (missing `choose`) |
| test1_choose_with_closure_illegal | not portable | tests Verus macro syntax (`choose(\|...\| ...)` with parentheses) | n/a |
| test1_tuple | ported | | **no** (missing `choose`) |
| test1_fails1_tuple | ported | | **no** (missing `choose`) |
| test1_fails2_tuple | ported | | **no** (missing `choose`) |
| test1_fails3_tuple | ported | | **no** (missing `choose`) |
| test_refine_tuple | ported | `choose_tuple::<(nat, nat), _>` as `choose(nat, lambda m, n: ...)` | **no** (missing `choose`) |
| test_refine_fail1_tuple | ported | | **no** (missing `choose`) |
| test_refine2_tuple | ported | | **no** (missing `choose`) |
| test1_choose_tuple_wrong_type | not portable | Rust type-ascription mismatch `(int, nat)` vs `choose_tuple` type | n/a |
| test1_choose_tuple_no_ascription_regression_1183 | ported | | **no** (missing `choose`) |
