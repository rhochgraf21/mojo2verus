# nonlinear.rs

`#[verifier(nonlinear)]` is `@nonlinear`; `assert(e) by(nonlinear_arith) requires A` is
`prove(e, by=nonlinear, requires=(A,))`; vstd `mul(x, z)`/`add(x, y)` on u32 are `UInt32(x * z)`/`UInt32(x + y)`.

| case | status | reason / notes | verdict match |
|---|---|---|---|
| test1 | ported | | yes |
| test2 | ported | | yes |
| test3 | ported | | yes |
| test4 | ported | int `x / d` (d > 0) as `x // d` | yes |
| test1_fails | ported | | yes |
| test2_fails | ported | | yes |
| test5 | ported | the helper asserts inside the `by(nonlinear_arith) { ... }` block are dropped (the DSL's `prove(by=nonlinear)` has no body); obligation and requires kept | yes |
| test6 | ported | | yes |
| test_requires | ported | | yes |
| test7 | ported | | yes |
| test3_fails | ported | | yes |
| test4_fails | ported | | yes |
| test_assert_nonlinear_by_in_nonlinear | ported | rejected by Verus (assert-by query inside a nonlinear fn) | yes |
| test_negative | ported | | yes |
| test_unexpected_vars | not portable | the error is about a variable used in the `by(nonlinear_arith)` body; the DSL has no body | n/a |
| test_complex_vars | ported | `let (b1, b2) = if ...` as a ghost tuple | yes |
| test_requires_no_block | ported | same Mojo as test_complex_vars (the case only differs in Verus block syntax) | yes |
| test_new_vars | not portable | `{let z = ...; e}` block expressions in assert/requires, nonlinear body statements, `loop` | n/a |
| nlarith1 | not portable | `#[ignore]`d in Verus (Z3 too slow); exec fn with `int` params | n/a |
| bad_assign_in_assert_by_nonlinear_issue3035 | not portable | assignment inside an `assert ... by` body (no body in the DSL) | n/a |
