# returns_postcondition.rs (14 cases: 1 ported, 13 not portable; 0/1 verdicts match)

`returns e` is sugar for `ensures ret == e`; it is ported as `@ensures(result == e)` where the rest of
the case has a Mojo counterpart.

| case | ported / not portable | reason or notes | verdict match |
|---|---|---|---|
| returns_basic | ported | `returns e` -> `@ensures(result == e)`; `20u8` in a proof fn -> `UInt8(20)` | NO: `@proof def proof_test() -> UInt8: return UInt8(20)` rejected ("returning int from a function declared to return UInt8"): proof fns returning fixed-width ints unsupported (missing feature). Without the 3 proof fns the exec part gives the expected 4 failures |
| wrong_type | not portable | type check of the `returns` clause itself | - |
| spec_fn_returns | not portable | `returns` on spec fn (clause-specific check) | - |
| spec_fn_returns_references_ret_param | not portable | name scoping of the `returns` clause | - |
| returning_unit_value | not portable | `returns ()`; duplicate fn names | - |
| default_trait_fn_with_returns | not portable | trait default method returning `&Self` | - |
| default_trait_fn_with_returns_override | not portable | trait default method, references | - |
| default_trait_fn_with_returns_conflict | not portable | trait `returns` conflict check | - |
| default_trait_fn_with_returns2 | not portable | trait method returning references | - |
| trait_returns_conflict | not portable | spec fns in traits, `returns` conflict check | - |
| trait_returns_on_trait_method_decl | not portable | spec fns declared in traits with per-impl bodies | - |
| trait_returns_on_trait_method_impl | not portable | spec fns in traits | - |
| returns_and_recommends_issue1834 | not portable | `#[verifier::allow_in_spec]` exec fn with `assume(false)` body used in specs | - |
| allow_in_spec_mut_ref | not portable | `allow_in_spec` | - |
