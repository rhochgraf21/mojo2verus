# let_else.rs

7 cases: 4 ported, 3 not portable; 4/4 ported verdicts match Verus.

Mojo has no `let PAT = e else { .. };`. Exec cases are ported with the equivalent guard
`if not x.isa[A](): <else block>` followed by `var a = x[A]`; `enum X { A(usize), B(bool) }` -> `Variant[UInt, Bool]`.

| case | status | reason / notes | verdict match |
|---|---|---|---|
| test_let_else_returns | ported | | yes (ok) |
| test_let_else_ensures_failed_no_unwind_condition2 | ported | unused `call_panic() -> !` omitted | yes (fail 1) |
| test_let_else_dots | not portable | `no_unwind when ..`, `-> !` external_body panic, `..` rest patterns in nested struct patterns | n/a |
| let_else_not_supported_in_proof | not portable | Verus's own let-else restriction in proof code (the Mojo guard form is ordinary code) | n/a |
| let_else_not_supported_in_spec | not portable | Verus's own let-else restriction in spec code | n/a |
| let_else_verus_parse_else | ported | | yes (fail 1) |
| let_else_just_a_normal_var | ported | irrefutable `let y = x else {..}` -> `var y = x` (the dead else block with `loop {}` has no form) | yes (fail 1) |
