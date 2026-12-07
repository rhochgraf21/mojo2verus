# quantifiers.rs

| case | status | reason / notes | verdict match |
|---|---|---|---|
| test1 | ported | inferred binder `exists\|i\|` as `exists(Int, ...)` | yes |
| test1_fails | ported | | yes |
| test2 | ported | | yes |
| test3 | ported | | yes |
| test1g | ported | generic spec fn `tr[A]` | **no** (translator: `tr(i)` with a `nat` binder instantiates `tr__int`, not the `tr__nat` asserted by `tr[nat](300)`, so the witness does not match) |
| test1g_fails | ported | | yes |
| test2g | ported | | **no** (same generic-instantiation gap as test1g) |
| test3g | ported | | **no** (same generic-instantiation gap as test1g) |
| test4 | ported | | yes |
| test4_fails | ported | | yes |
| test_nested_assert_forall_by_regression_155 | not portable | generic `Map<S, T>` (Map ops `remove`/`union_prefer_right`), `assert forall ... by` bodies with lets, `assert_maps_equal!` | n/a |
| manual_trigger | ported | multi-trigger `#![trigger s[i], s[j]]` as two `trigger()` marks in one quantifier | yes |
| assert_forall_triggers_regression_335 | ported | empty-body `assert forall ... by {}` as `prove(forall(...))` | yes |
| assert_forall_triggers_regression_470 | ported | `#![auto]` = no annotation | yes |
| assert_forall_invalid_attr | not portable | tests Verus attribute syntax (`#![autos]`) | n/a |
| forall_auto_parens_regression_378 | not portable | tests Verus macro syntax (`forall (\|...\| ...)`) | n/a |
| test_inner_triggers_broadcast_forall | not portable | `broadcast proof fn` / `broadcast use` | n/a |
| test_ensures_malformed_trigger_regression_3188 | not portable | tests Verus attribute syntax error | n/a |
| test_trigger_with_expression_should_be_disallowed_regression_1456 | not portable | tests Verus attribute syntax (`#[trigger a(x)]`) | n/a |
