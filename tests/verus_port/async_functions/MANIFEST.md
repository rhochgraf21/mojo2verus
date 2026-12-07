# async_functions.rs

16 cases: 10 ported, 6 not portable; 9/10 ported verdicts match Verus.

| case | status | reason / notes | verdict match |
|---|---|---|---|
| test_basic_async_function_ensures_pass | ported |  | yes (expect ok, got ok) |
| test_basic_async_function_ensures_fail | ported |  | yes (expect fail 1, got fail 1) |
| test_basic_async_function_and_await | ported |  | yes (expect ok, got ok) |
| test_basic_async_function_util | not portable | vstd `future.awaited()` / `future@` specs on a pending future have no Mojo counterpart | n/a |
| test_basic_async_function_lifetime_fail | ported | gap (bug): the translator accepts reassigning `x` while a pending coroutine holds it as a `ref` argument (PLAN says borrowed roots of pending coroutines are read-only) | no (expect reject, got ok) |
| test_basic_async_function_nested_pass | not portable | async fn returning `impl Future` plus `ret.awaited() ==> ret@` specs | n/a |
| test_await_outside_of_async_function_fail | ported | rejected (translator) | yes (expect reject, got rejected at translate) |
| test_async_function_external_specification | not portable | `#[verifier(external)]` + `external_fn_specification` | n/a |
| test_async_function_mut_ref_ok | ported | adds `_ = x` after the await: the translator requires a use after the await (MOCO-771) | yes (expect ok, got ok) |
| unit_return_value_issue2321 | ported |  | yes (expect ok, got ok) |
| async_impl_future_trait_issue2521 | not portable | Rust `impl Future` in trait return position / external code | n/a |
| async_spec_fn | ported | rejected by the translator | yes (expect reject, got rejected at translate) |
| async_proof_fn | ported | rejected by the translator | yes (expect reject, got rejected at translate) |
| async_with_returns | ported |  | yes (expect fail 2, got fail 2) |
| async_with_allow_in_spec | not portable | `#[verifier::allow_in_spec]` attribute | n/a |
| async_with_mismatch_type | not portable | internal `verus_macro` ensures-binder syntax | n/a |
