# loops_no_spinoff.rs

61 cases: 45 ported, 16 not portable. Ported verdicts matching Verus: 39/45.

Every case here runs under `#[verifier::loop_isolation(false)]`, which is what mojo2verus emits for every
exec function, so semantics coincide. `exec_allows_no_decreases_clause` -> `@partial`; `loop` -> `while True:`.

| case | status | reason / notes | verdict match |
|---|---|---|---|
| spinoff_attribute | ported | module-level `#![verifier::loop_isolation(false)]` is mojo2verus's default | yes |
| spinoff_attribute_fail | ported | **legitimate difference (loop isolation)**: `#[verifier::loop_isolation(true)]` on the fn cannot be expressed; mojo2verus always uses loop_isolation(false) and verifies (got ok, Verus fail 1) | no |
| basic_while | ported |  | yes |
| basic_while_fail1 | ported |  | yes |
| basic_while_fail2 | ported |  | yes |
| complex_while | not portable | block expression with side effects as the loop condition | n/a |
| complex_while_fail1 | not portable | block loop condition | n/a |
| complex_while2 | not portable | block loop condition with `proof { }` | n/a |
| complex_while2_fail | not portable | block loop condition | n/a |
| test_variables_havoc_basic | ported |  | yes |
| test_variables_not_havoc_basic | ported |  | yes |
| test_variables_no_effect_basic | ported |  | yes |
| test_variables_havoc_nested | ported |  | yes |
| test_variables_not_havoc_nested | ported |  | yes |
| test_variables_no_effect_nested | ported |  | yes |
| basic_loop | ported | ghost mutable var via `ghost(...)` | yes |
| basic_loop_fail | ported |  | yes |
| basic_loop_new_vars | not portable | `let` bindings inside invariant expressions | n/a |
| mut_ref_havoc_loop_1_regression_231 | ported |  | yes |
| mut_ref_havoc_loop_2_regression_231 | ported |  | yes |
| loop_termination_unsupported | ported |  | yes |
| example_loop_break | ported |  | yes |
| example_loop_break_fail1 | ported |  | yes |
| example_loop_break_fail3 | ported |  | yes |
| example_loop_break_fail4 | ported |  | yes |
| example_loop_continue | ported |  | yes |
| example_loop_continue_fail | ported |  | yes |
| infinite_loop | ported |  | yes |
| loop_break_false | ported |  | yes |
| loop_break_false_y | not portable | loop labels; Mojo has no labeled loops (unlabeled equivalent = loop_break_false) | n/a |
| while_b | ported |  | yes |
| while_b_fail | ported |  | yes |
| while_b2 | ported |  | yes |
| while_b2_x | not portable | labeled `break 'x` out of an inner loop | n/a |
| while_b2_y | not portable | loop labels; Mojo has no labeled loops (unlabeled equivalent = while_b2) | n/a |
| while_to_loop_break | ported |  | yes |
| loop_infinite2 | ported |  | yes |
| loop_infinite2y | not portable | loop labels; Mojo has no labeled loops (unlabeled equivalent = loop_infinite2) | n/a |
| loop_infinite2x | not portable | labeled `break 'x` | n/a |
| loop2_ok | ported |  | yes |
| loop2_ok_y | not portable | loop labels; Mojo has no labeled loops (unlabeled equivalent = loop2_ok) | n/a |
| loop2_fail1 | not portable | labeled `break 'x` | n/a |
| loop2_fail2 | ported |  | yes |
| loop_decreases1 | ported |  | yes |
| loop_decreases2 | ported |  | yes |
| loop_decreases3 | not portable | labeled `continue 'a` | n/a |
| loop_references_old_version_of_mut_var | ported | **missing feature**: `old(a)` in loop invariants rejected ("old() is only meaningful in @ensures") | no |
| boxed_args_are_havoced_regression_340 | ported | private field + closed `view` -> struct field `x.t` | yes |
| iter_loop | not portable | Rust `Range` iterator API (`into_iter`, `next`, `iter.start`) | n/a |
| for_loop1 | ported | `assert(x == iter.index())` omitted (x is the index of a 0..10 range) | yes |
| for_loop2 | ported | block range end `({let z = end; non_spec(); z})` evaluated before the loop | yes |
| for_loop3 | ported | `iter.seq()[i]` -> `i`; **missing feature**: `range(n)` with `n: UInt32` ("range bounds must be Int") | no |
| for_loop_vec_iterator | ported | `iter.index()` -> `loop_index()` | yes |
| loop_continue_no_break_spinoff | ported |  | yes |
| recursive_call_in_loop2 | ported | **translator bug**: bare early `return` in a None-returning def rejected ("expression statement without effect") | no |
| recursive_call_in_loop3 | ported | same bare-`return` bug | no |
| recursive_call_in_loop_mut_ref | ported | same bare-`return` bug (would next hit `old(x)` in a loop invariant) | no |
| allow_complex_invariants_basic | ported | invariant_except_break/invariant -> invariant/invariant | yes |
| allow_complex_invariants_error_requires_no_isolation | not portable | Verus attribute check (`allow_complex_invariants` with `loop_isolation(true)`) | n/a |
| allow_complex_invariants_fail | ported | invariant_except_break -> invariant (no break: checked at entry and end of body) | yes |
| break_with_differing_isolation_levels_issue2690 | not portable | labeled `break 'outer` and per-loop isolation attributes | n/a |
