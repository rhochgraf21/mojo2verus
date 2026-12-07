# functions.rs (10 cases, 0 ported)

| case | ported / not portable | reason or notes | verdict match |
|---|---|---|---|
| test_use_fun_ext | not portable | spec closures `\|i: int\| i + 1` and `=~=` on `spec_fn` values (no Mojo spec-closure values) | - |
| test_use_fun_ext2 | not portable | generic spec fn returning a `spec_fn` closure | - |
| test_ensures_returns_default_regression_392_1 | not portable | binds and compares the unit value `()` (`let x: () = f(); assert(x == ())`) | - |
| test_ensures_returns_default_regression_497 | not portable | `let x: () = z.foo()` unit binding of a trait method call | - |
| test_ensures_returns_default_regression_392_2 | not portable | deferred-init unit variable `let x: ();` assigned from a call | - |
| test_ensures_returns_default_regression_392_3 | not portable | unit value passed as an argument `takes_unit(returns_unit())` | - |
| test_returns_named_unit | not portable | named unit return `-> (u: ())` | - |
| test_async_external_fn_accepted | not portable | `#[verifier(external)]` async fn returning Result (attribute test) | - |
| test_non_async_opaque_types_disallowed | not portable | Rust `type OT = impl Foo` | - |
| test_ensures_name_collision | not portable | return value named like the function (Mojo always names it `result`) | - |
