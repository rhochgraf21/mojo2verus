# expr_stmts.rs (4 cases, 0 ported)

| case | ported / not portable | reason or notes | verdict match |
|---|---|---|---|
| test_stmts_expr_1 | not portable | block expression as a call argument (`id({ a = a + 1; a })`); Mojo has no block expressions | - |
| test_stmts_expr_2 | not portable | block expression yielding a `&u64` reference | - |
| test_stmts_expr_3 | not portable | `#[ignore]`d in Verus; block expression yielding `&mut` | - |
| test_stmts_expr_ref_mut | not portable | `#[ignore]`d in Verus; `&mut` returned from a block, println/Debug | - |
