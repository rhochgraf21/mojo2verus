# scope.rs (10 cases, 0 ported)

Every case rebinds a name in the same scope (`let mut x = 6; ...; let x = 7;`) and most also use block
expressions (`let y = { ...; x };`). Mojo rejects same-scope redeclaration ("invalid redefinition of 'x'",
checked with `mojo run`) and has no block expressions, so no case has a faithful Mojo counterpart.

| case | ported / not portable | reason or notes | verdict match |
|---|---|---|---|
| test1 | not portable | same-scope shadowing `let x = 7` after `let mut x` (Mojo: invalid redefinition); bare `{ }` block scope | - |
| test1_fails | not portable | same as test1 | - |
| test2 | not portable | same-scope shadowing | - |
| test2_fails | not portable | same-scope shadowing | - |
| test3 | not portable | same-scope shadowing; block expression `let y = { ... }` | - |
| test3_fails | not portable | same as test3 | - |
| test4 | not portable | same-scope shadowing; nested block expressions | - |
| test4_fails | not portable | same as test4 | - |
| test5 | not portable | same-scope shadowing; block expressions | - |
| test5_fails | not portable | same as test5 | - |
