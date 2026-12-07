# exec_termination.rs

25 cases: 19 ported, 6 not portable. Ported verdicts matching Verus: 16/19.

`exec_allows_no_decreases_clause` (fn attribute or crate option) -> `@partial`; `decreases` errors (VIR errors in
Verus) are `reject`, and mojo2verus reaches them as Verus errors ("loop/recursive function must have a decreases clause").

| case | status | reason / notes | verdict match |
|---|---|---|---|
| recursive_exec_function_with_decreases_clause | ported | **translator bug**: the spec twin of a recursive fn over `UInt64` is emitted over `int` without nonnegativity, so its `decreases i` fails ("could not prove termination" at the twin) | no |
| recursive_exec_function_with_decreases_clause_exec_allows_no_decreases_clause | ported | same spec-twin termination bug (Verus: ok with warning) | no |
| recursive_exec_function_with_decreases_clause_exec_allows_no_decreases_clause_no_warning | not portable | tests a lint-suppression attribute (`allow(decreases_when_exec_allows_no_decreases_clause)`); program identical to the previous case | n/a |
| recursive_exec_function_with_decreases_clause_exec_allows_no_decreases_clause_fails | ported | got fail 2: the intended `a(i)` termination failure plus the spec-twin termination bug | no |
| recursive_exec_function_needs_decreases_clause | ported |  | yes |
| mutually_recursive_exec_functions_need_decreases_clause | ported | `0 < i` -> `i > 0` (Mojo cannot compare an int literal on the left with UInt64) | yes |
| mutually_recursive_exec_functions_with_extra_dependency_need_decreases_clause | not portable | `external_body` + `extra_dependency` | n/a |
| mutually_recursive_exec_functions_in_different_modules_need_decreases_clause | not portable | Rust modules / cross-module paths | n/a |
| while_loop_needs_decreases_clause | ported |  | yes |
| nested_while_loops_need_decreases_clauses | ported |  | yes |
| loop_with_break_with_decreases_clause | ported | invariant_except_break/invariant/ensures -> invariant/invariant/loop_ensures | yes |
| loop_with_break_need_decreases_clause | ported |  | yes |
| for_loop_with_decreases_clause | ported | `10 - iter.index()` -> `10 - x` | yes |
| for_loop_2_with_decreases_clause | ported |  | yes |
| for_loop_doesnt_need_explicit_decreases_clause | ported |  | yes |
| nontermination_infinite_loop_allowed_with_attribute | ported |  | yes |
| nontermination_infinite_loop_with_ghost_allowed_with_attribute | ported |  | yes |
| exec_recursive_function_with_while_loop_with_loop_isolation_false | ported | `mut i: u64` param -> `var i: UInt64`; `0 < i` -> `i > 0` | yes |
| exec_recursive_function_with_while_loop_assume_termination | not portable | `#[verifier::assume_termination]` has no mojo2verus counterpart | n/a |
| exec_terminating_function_can_call_nonterminating_function | ported |  | yes |
| exec_termination_flag_1 | not portable | attribute on a trait method declaration (Verus attribute check) | n/a |
| exec_termination_flag_2 | ported | trait static method; impl method marked `@partial` | yes |
| exec_termination_flag_3 | not portable | crate-wide `exec_allows_no_decreases_clause` option (program otherwise = exec_termination_flag_2) | n/a |
| exec_termination_flag_4 | ported |  | yes |
| exec_termination_flag_5 | ported | trait default method marked `@partial` | yes |
