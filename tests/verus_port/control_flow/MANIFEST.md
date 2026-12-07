# control_flow.rs

35 cases: 10 ported, 25 not portable. Ported verdicts matching Verus: 7/10.

Most cases test Rust expression-level control flow (block expressions, `()` values, never type, evaluation order
of side-effecting sub-expressions) with no Mojo counterpart. Where the case only needs `let x = if b { v } else { return };`,
the port uses Mojo's statement form (declare `x`, assign or `return` in each branch).

| case | status | reason / notes | verdict match |
|---|---|---|---|
| distinguish_returns_and_implict_units | not portable | Rust block/`if` expressions with `return`/never type in expression position; Mojo has no block expressions; unit values `equal(x, ())` | n/a |
| postconditions_fail_in_returns_in_conditional | ported | **translator bug**: bare early `return` in a None-returning def rejected ("expression statement without effect") | no |
| return_from_if_else_fail | ported | **translator bug**: bare early `return` in a None-returning def rejected ("expression statement without effect") | no |
| return_from_match_fail | not portable | `let x = match foo { A => return, B => 7 }` on a unit-variant enum; Mojo has no enums / match expressions | n/a |
| implicit_unit_block_fail | not portable | unit-valued blocks and `equal(x, ())` | n/a |
| implicit_unit_conditional_fail | not portable | unit-valued `if` expressions | n/a |
| return_in_let_fail | not portable | `return` inside a block expression initializer `{ return 1; 3 }` | n/a |
| final_stmt_return_fail | ported |  | yes |
| short_circuit_returns_fail | not portable | Rust block/`if` expressions with `return`/never type in expression position; Mojo has no block expressions (`{ return; } || true`, `{..} + 5`) | n/a |
| misc_never_returns_fail | not portable | block expression as `if` condition and `return { return 3; 5 }`; dead code after `return` | n/a |
| conditionals_units_return_fail | not portable | unit-valued `if true { () }` expression | n/a |
| block_with_no_return_as_arg | not portable | `foo({ return; })` (never-typed block as argument) | n/a |
| block_with_no_return_as_arg2 | not portable | same | n/a |
| block_with_no_return_as_arg3 | not portable | same | n/a |
| conditional_with_infinite_loop | ported | statement form; `fn main(b: bool)` renamed `test` (Mojo `main` takes no arguments) | yes |
| conditional_with_infinite_while_loop | ported | statement form | yes |
| return_inside_while | ported | **translator bug**: bare early `return` in a None-returning def rejected ("expression statement without effect") | no |
| return_value_in_one_match_arm | not portable | `match` on a unit-variant enum with `return` in an arm; Mojo has no enums | n/a |
| requires_in_conditional_pure | ported |  | yes |
| requires_in_conditional_impure | ported |  | yes |
| requires_in_conditional_implicit_unit | ported |  | yes |
| requires_in_conditional_never | ported |  | yes |
| closure_call_eval_order | not portable | block expressions in callee/argument position of a closure call | n/a |
| expressions_with_no_side_effects | not portable | expression statements of spec/proof calls (`some_int(12);`, `7 + lemma();`) | n/a |
| side_effects_in_arg_call | not portable | side effects inside block expressions in argument/operand position (evaluation order); Mojo has no block expressions | n/a |
| side_effects_in_arg_tuple_ctor | not portable | side effects inside block expressions in argument/operand position (evaluation order); Mojo has no block expressions | n/a |
| side_effects_in_arg_paren_style_ctor | not portable | side effects inside block expressions in argument/operand position (evaluation order); Mojo has no block expressions | n/a |
| side_effects_in_arg_struct_style_ctor | not portable | side effects inside block expressions in argument/operand position (evaluation order); Mojo has no block expressions | n/a |
| side_effects_in_arg_struct_style_ctor_with_update | not portable | side effects inside block expressions in argument/operand position (evaluation order); Mojo has no block expressions | n/a |
| side_effects_in_arg_struct_style_ctor_with_update2 | not portable | side effects inside block expressions in argument/operand position (evaluation order); Mojo has no block expressions | n/a |
| side_effects_in_arg_array_literal | not portable | side effects inside block expressions in argument/operand position (evaluation order); Mojo has no block expressions | n/a |
| side_effects_in_arg_bin_op | not portable | side effects inside block expressions in argument/operand position (evaluation order); Mojo has no block expressions | n/a |
| side_effects_in_arg_bin_opr | not portable | side effects inside block expressions in argument/operand position (evaluation order); Mojo has no block expressions | n/a |
| side_effects_in_arg_with_short_circuiting | not portable | side effects inside block expressions in argument/operand position (evaluation order); Mojo has no block expressions | n/a |
| chained_inequality_evaluation_order | not portable | chained comparisons with side-effecting block operands in proof code | n/a |
