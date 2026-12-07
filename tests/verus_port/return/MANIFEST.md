# return.rs (13 cases: 8 ported, 5 not portable; 3/8 verdicts match)

| case | ported / not portable | reason or notes | verdict match |
|---|---|---|---|
| test1 | ported | | yes |
| test1_fails1 | ported | | yes |
| test1_fails2 | ported | | yes |
| test2 | ported | bare `return` | NO: translator "expression statement without effect" on a bare `return` (bug; reproduced in a 4-line file) |
| test2_fails | ported | bare `return` | NO: same bare-`return` bug |
| test3 | ported | `exec_allows_no_decreases_clause` -> `@partial` | NO: same bare-`return` bug |
| test3_fails | ported | loop without `invariant(b)` | NO: same bare-`return` bug. Note: the translator emits `#[verifier::loop_isolation(false)]`, so even after the fix this port may verify where Verus (default loop isolation) fails |
| regression_215 | ported | `return ()` -> `return` | NO: same bare-`return` bug |
| returning_named_unit_issue1108 | not portable | named unit return `-> (n: ())`, `ensures n == ()` | - |
| return_unit_trait_issue1278 | not portable | trait proof fn returning `()` generically | - |
| trait_clone_unit_issue1108 | not portable | trait impl for `()`, `View` | - |
| trait_impl_return_unit_issue1108 | not portable | trait impl for `()` | - |
| generic_spec_funs_returning_unit_issue1108 | not portable | unit-returning spec fns in traits | - |
