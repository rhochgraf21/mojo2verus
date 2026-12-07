# basic.rs (63 cases: 35 ported, 28 not portable; 26/35 verdicts match)

Conventions: an exec `fn` taking `int`/`nat` parameters becomes a `@proof def` (Mojo exec code has no
mathematical integers), and its `let`s become `ghost(...)` locals. A Rust block expression with a side effect
(`{ x = x + 1; b }`) becomes a call to a small helper with the same effect and an exact contract.

| case | ported / not portable | reason or notes | verdict match |
|---|---|---|---|
| test1 | ported | | yes |
| test1_fails | ported | | yes |
| test2 | ported | `uninterp spec fn` -> `@spec @trusted` bodyless def | yes |
| test2_fails | ported | | yes |
| test_assign | ported | ghost locals | yes |
| test_assign_mut | ported | ghost reassignment `c = ghost(c + b)` in a @proof def | NO: translator emits `proof { c = ...; }` inside a proof fn, Verus rejects (bug) |
| test_spec_fn | ported | `hide(f2)` at the start of the only user -> `@opaque` f2 | yes |
| test_requires2 | not portable | checks the `proof_note` label in the diagnostic | - |
| test_requires3 | ported | proof_note attribute dropped (labels only) | yes |
| test_ret | ported | proof_note attribute dropped | yes |
| test_proof_note_on_requires | not portable | proof_note attribute | - |
| test_multiple_proof_notes_on_requires | not portable | proof_note attribute | - |
| test_proof_note_on_ensures | not portable | proof_note attribute | - |
| test_multiple_proof_notes_on_ensures | not portable | proof_note attribute | - |
| test_proof_note_on_assert | not portable | proof_note attribute | - |
| test_multiple_proof_notes_on_assert | not portable | proof_note attribute | - |
| test_proof_note_on_assume_with_no_cheating | not portable | proof_note attribute, `--no-cheating` | - |
| test_multiple_proof_notes_on_assume | not portable | proof_note attribute | - |
| test_custom_err_on_assert | not portable | custom_err attribute | - |
| test_multiple_custom_errs_on_assert | not portable | custom_err attribute | - |
| test_custom_err_on_assume_with_no_cheating | not portable | custom_err attribute | - |
| test_custom_err_on_requires | not portable | custom_err attribute | - |
| test_custom_err_on_ensures | not portable | custom_err attribute | - |
| test_ret2 | ported | ghost reassignment in a @proof def | NO: same `proof { }` in proof fn bug as test_assign_mut |
| test_exec_fun1 | ported | | yes |
| test_ensures_ret_val_collision | not portable | tuple-pattern named return `-> ((_, n): ...)`; Mojo's return is always `result` | - |
| test_short_circuit | ported | block side effect -> `bump_then(x, b)` helper | yes |
| test_short_circuit1 | not portable | proof-mode `imply(a, { x = add(x, 1); b })`: block expression in ghost code, no Mojo counterpart | - |
| test_short_circuit2 | ported | helper as in test_short_circuit | yes |
| test_short_circuit3 | ported | helper as in test_short_circuit | yes |
| test_paren | ported | nested braces/parens have no Mojo syntax; the if/else statements remain | yes |
| test_fail_assign_non_mut | not portable | Mojo has no immutable `let` locals | - |
| test_fail_return_value_parameter_same_name | not portable | named return value syntax | - |
| test_ensures_type_inference | ported | | yes |
| test_decl_init_let_pass | ported | `var x: UInt64` then assignment | yes |
| test_decl_init_let_fail | ported | | yes |
| bool_xor | ported | `True ^ True` | NO: translator rejects "`^` on Bool and Bool" (missing feature) |
| bool_xor_fails | ported | | NO: same `^` on Bool gap |
| test_init_spec_param_fail_1 | ported | | yes (rejected at translate) |
| test_init_spec_param_fail_2 | ported | | yes (rejected at translate) |
| equal_regression_148 | not portable | `#[ignore]`d in Verus | - |
| test_big_and | ported | `&&&` -> `and` | yes |
| test_big_and_fail | ported | | yes |
| test_big_or | ported | `\|\|\|` -> `or` | yes |
| test_big_or_fail | not portable | refers to an undefined identifier `fails` (relies on Rust parsing quirks) | - |
| test_big_and_syntax_vs_forall | not portable | `&&&`/forall parsing-scope test | - |
| test_compound_assign | ported | Rust `/` on unsigned -> `//` | NO: `old(y)` inside a body `prove` rejected ("old() is only meaningful in @ensures"); also `x += 100` on a ghost local of a @proof def rejected ("`var` in a @proof function") and ghost reassignment hits the proof-block bug. The exec parts (test1 minus old, test3a/b) verify |
| test_compound_assign_fail | ported | | yes |
| test_spec_eq_type_error_1 | ported | `a == b` with UInt64 vs Optional[UInt64] | yes (rejected at translate) |
| test_spec_eq_type_error_2 | not portable | `Arc` | - |
| test_spec_eq_type_error_3 | not portable | `spec_fn` type | - |
| test_spec_eq_type_error_4 | not portable | trait associated type projection | - |
| test_spec_eq_type_error_5 | not portable | Rust closure value compared in spec | - |
| test_spec_eq_trait_error | not portable | Verus-internal `SpecEq` trait | - |
| test_mut_param | ported | by-value `mut x` -> `var x` | NO: `@proof def test3(var x: int)` rejected ("@spec/@proof functions take only immutable arguments", missing feature); without test3 the rest gives the expected 1 failure |
| test_mut_param_spec_fail | ported | | yes (rejected at translate) |
| test_mut_self | ported | `mut self` -> `var self` | NO: emitted `pub fn test(self)` without `mut`, rustc E0594 "cannot assign to self.i" (bug) |
| test_rlimit_20 | ported | `@rlimit(20)` | yes |
| test_rlimit_inf | ported | `@rlimit(infinity)` | NO: "@rlimit takes one integer literal" (missing feature) |
| test_bodyless_fn | not portable | trait with spec fn and bodyless exec fn (syntax test) | - |
| destructuring_assignment_unsupported | not portable | tests a Verus limitation (Mojo supports tuple assignment) | - |
| ensures_clause_no_named_ret_value | ported | | yes |
| test_bitwise_bool_ops | ported | side-effect blocks -> `set_then(s, k, b)` helper | NO: `a \| b` on Bool rejected ("unsupported: expression `or_expr`", missing feature; `&`, `\|=`, `&=` presumably too) |
