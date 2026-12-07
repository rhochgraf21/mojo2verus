# assert_forall_by.rs

`assert(e) by { reveal(f1); }` is `prove(e, by=reveal(f1))`; `assert forall|x| P by { reveal(f1); }` is
`prove(forall(T, lambda x: P), by=reveal(f1))` (these bodies never use `x`); an empty `by {}` is a plain `prove`.

| case | status | reason / notes | verdict match |
|---|---|---|---|
| test_assertby1 | ported |  | **no** — missing feature: `prove(e, by=reveal(f))` (translator: "unknown function `reveal`") |
| test_assertby1_fail1 | ported |  | **no** — missing feature: `prove(e, by=reveal(f))` (translator: "unknown function `reveal`") |
| test_assertby1_fail2 | ported |  | **no** — missing feature: `prove(e, by=reveal(f))` (translator: "unknown function `reveal`") |
| test_assertby1_fail3 | not portable | `tracked` parameters (mode error) | n/a |
| test_forallstmt1 | ported |  | **no** — missing feature: `prove(e, by=reveal(f))` (translator: "unknown function `reveal`") |
| test_forallstmt1_fail1 | ported |  | **no** — missing feature: `prove(e, by=reveal(f))` (translator: "unknown function `reveal`") |
| test_forallstmt1_fail2 | ported |  | **no** — missing feature: `prove(e, by=reveal(f))` (translator: "unknown function `reveal`") |
| test_forallstmt1_fail3 | not portable | `tracked` parameters (mode error) | n/a |
| test_forallstmt2 | ported |  | **no** — missing feature: `prove(e, by=reveal(f))` (translator: "unknown function `reveal`") |
| test_forallstmt2_fails1 | ported |  | **no** — missing feature: `prove(e, by=reveal(f))` (translator: "unknown function `reveal`") |
| test_forallstmt2_fails2 | ported |  | **no** — missing feature: `prove(e, by=reveal(f))` (translator: "unknown function `reveal`") |
| test_scope | ported |  | yes |
| test_forallstmt_typ | ported |  | **no** — missing feature: `prove(e, by=reveal(f))` (translator: "unknown function `reveal`") |
| test_forallstmt_typ_fails | ported |  | yes |
| test_assertby1_let | not portable | `{let a = 3; ...}` block expression in an assert | n/a |
| test_forallstmt_let | not portable | `{let a = 1; ...}` block expression in a quantifier body | n/a |
| test_forallstmt_implies | ported |  | yes |
| test_forallstmt_implies_no_warning | not portable | only differs from test_forallstmt_implies by `#[verifier::allow(assert_forall_implication)]` (warning control); same Mojo | n/a |
