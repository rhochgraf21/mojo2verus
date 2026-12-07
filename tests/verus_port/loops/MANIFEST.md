# loops.rs

82 cases: 50 ported, 32 not portable. Ported verdicts matching Verus: 38/50.

Mapping notes: Rust `loop` -> `while True:`; `exec_allows_no_decreases_clause` -> `@partial`;
`invariant_except_break A` + `invariant B` + `ensures C` -> `invariant(A)`, `invariant(B)`, `loop_ensures(C)`
(mojo2verus emits every exec fn with `loop_isolation(false)`: plain invariants are checked at the loop head,
facts at `break` flow past the loop, `loop_ensures` is asserted after the loop — so a failing loop `ensures`
is reported after the loop rather than at the `break`; the failure count is unchanged). `*old(x)` in requires
-> `x`; `*final(x)` in ensures -> `x`. `iter.index()` of a `0..n` range is the Mojo loop variable itself.

| case | status | reason / notes | verdict match |
|---|---|---|---|
| basic_while | ported | | yes |
| while_let_loop | not portable | `while let` with an enum pattern; Mojo has no `while let` | n/a |
| basic_while_fail1 | ported | | yes |
| basic_while_fail2 | ported | | yes |
| complex_while | not portable | block expression with side effects as the loop condition (`while {x = x + 1; i < 10}`) | n/a |
| complex_while_fail1 | not portable | same (block condition) | n/a |
| complex_while2 | not portable | same (block condition with `proof { }`) | n/a |
| complex_while2_fail | not portable | same | n/a |
| test_variables_havoc_basic | ported | | yes |
| test_variables_not_havoc_basic | ported | | yes |
| test_variables_no_effect_basic | ported | shadowing `var k` in the loop body | yes |
| test_variables_havoc_nested | ported | | yes |
| test_variables_not_havoc_nested | ported | | yes |
| test_variables_no_effect_nested | ported | | yes |
| basic_loop | ported | ghost mutable var -> `var a = ghost(5)`, `a = ghost(a + 1)` | yes |
| basic_loop_fail | ported | | yes |
| basic_loop_new_vars | not portable | `let` bindings inside invariant expressions (`({let b: int = 0; a > b})`); Mojo specs have no let-expressions | n/a |
| regression_11_incorrect_loop_header | not portable | `#[ignore]`d in Verus | n/a |
| mut_ref_havoc_loop_1_regression_231 | ported | `&mut bool` -> `mut x: Bool` | yes |
| mut_ref_havoc_loop_2_regression_231 | ported | | yes |
| loop_termination_supported | ported | | yes |
| example_loop_break | ported | invariant_except_break/ensures mapping | yes |
| example_loop_break_fail1 | ported | | yes |
| example_loop_break_fail2 | ported | | yes |
| example_loop_break_fail3 | ported | failing `ensures` reported after the loop instead of at `break` | yes |
| example_loop_break_fail4 | ported | | yes |
| example_loop_continue | ported | | yes |
| example_loop_continue_fail | ported | | yes |
| infinite_loop | ported | | yes |
| loop_break_false | ported | | yes |
| loop_break_false_y | not portable | loop labels (`'y:`); Mojo has no labels (unlabeled equivalent = loop_break_false) | n/a |
| loop_break_value | not portable | `break value` from `loop` (loop expressions) | n/a |
| loop_break_value_wrong_result | not portable | `break value` | n/a |
| loop_break_value_requires_no_isolation | not portable | `break value` + Verus attribute error | n/a |
| while_b | ported | | yes |
| while_b_ok | ported | loop `ensures` -> `loop_ensures` | yes |
| while_b_fail | ported | | yes |
| while_b2 | ported | | yes |
| while_b2_x | not portable | labeled `break 'x` out of an inner loop | n/a |
| while_b2_y | not portable | loop labels (unlabeled equivalent = while_b2) | n/a |
| while_to_loop_ensures | ported | **legitimate difference**: Verus turns a `while` with `ensures` into a `loop` and loses `!b`; mojo2verus keeps the `while` (loop_ensures is an assert after it), so `not b` verifies (got ok, Verus fail 1) | no |
| while_to_loop_break | ported | | yes |
| loop_infinite2 | ported | | yes |
| loop_infinite2y | not portable | loop labels (unlabeled equivalent = loop_infinite2) | n/a |
| loop_infinite2x | not portable | labeled `break 'x` | n/a |
| loop2_ok | ported | | yes |
| loop2_ok_y | not portable | loop labels (unlabeled equivalent = loop2_ok) | n/a |
| loop2_fail1 | not portable | labeled `break 'x` | n/a |
| loop2_fail2 | ported | Verus fails at `break` (invariant must hold at break under isolation); port fails at the assert after the loop | yes |
| loop_decreases1 | ported | | yes |
| loop_decreases2 | ported | | yes |
| loop_decreases3 | not portable | labeled `continue 'a` | n/a |
| loop_references_old_version_of_mut_var | ported | **missing feature**: `old(a)` in loop invariants rejected ("old() is only meaningful in @ensures") | no |
| boxed_args_are_havoced_regression_340 | ported | private field + closed `view` -> struct field `x.t` (module privacy not representable, irrelevant to verdict) | yes |
| while_continue_panic_regression_421 | not portable | `#[ignore]`d in Verus | n/a |
| iter_loop | not portable | Rust `Range` iterator API (`into_iter`, `next`, `iter.start`) | n/a |
| for_loop_history | ported | `y.history()` -> `v[:loop_index()]`; **missing feature**: list slices in specs ("keyword subscript or slice on Seq") | no |
| for_loop_slice | ported | `iter.index()` -> `loop_index()` | yes |
| for_loop1 | ported | `assert(x == iter.index())` omitted (x is the index of a 0..10 range) | yes |
| for_loop2 | ported | **legitimate difference (loop isolation)**: modifying `end` loses the range bound only under isolation; mojo2verus verifies (Verus fail 1; loops_no_spinoff.rs::for_loop2 expects Ok). Block range end evaluated before the loop | no |
| for_loop3 | ported | `iter.seq()[i]` -> `i`; **missing feature**: `range(n)` with `n: UInt32` ("range bounds must be Int") | no |
| loop_invariant_except_break_nonlinear | ported | `by(nonlinear_arith) requires` -> `prove(..., by=nonlinear, requires=...)` | yes |
| loop_continue_no_break | ported | **legitimate difference (loop isolation)**: with `i = 7`, `while i < 5` bodies are unreachable without isolation, so test_fail_at_continue and test_fail_at_end_after_continue verify (got fail 2, Verus fail 4) | no |
| recursive_call_in_loop_spec_fn_decrease | ported | **translator bug**: `@spec def f(x: UInt32) -> UInt32: return x` emits `x as int` in a `u32`-returning spec fn (rustc E0308) | no |
| recursive_call_in_loop1 | ported | **translator bug**: bare early `return` in a None-returning def rejected ("expression statement without effect") | no |
| recursive_call_in_loop2 | ported | same bare-`return` bug | no |
| recursive_call_in_loop_mut_ref | ported | same bare-`return` bug (would next hit `old(x)` in a loop invariant) | no |
| loop_via_subrange | ported | `src@[lo..hi]` -> `src[lo:hi]`; **missing feature**: list slices in specs | no |
| loop_isolation_false_requires_allow_complex_invariants | not portable | Verus attribute check (`allow_complex_invariants`) | n/a |
| for_loop_after_pushes | not portable | Vec API with no List counterpart (`swap_remove`, `append(&mut)`) and `seq!` literals | n/a |
| for_loop_with_break | not portable | prophetic iterator ghost state, `Seq::drop_last`, `assert forall ... by`, sequence slicing | n/a |
| rev_iter | not portable | iterator adapter `.iter().rev()` with `iter.seq()` | n/a |
| map_iter | not portable | iterator adapter `.map(closure)` with exec closure specs | n/a |
| test_vecdeque_for_loop | not portable | VecDeque, broadcast lemmas, `by (compute)` | n/a |
| test_vecdeque_rev_for_loop | not portable | VecDeque reverse iterator | n/a |
| test_nested_for_loops | ported | `0u64..3u64` -> `range(UInt64(0), UInt64(3))`; **missing feature**: non-Int range bounds | no |
| test_for_loop_search | ported | `match result` in ensures -> `is None` / `.value()` | yes |
| test_for_loop_with_pattern_binding_issue2495 | not portable | tuple pattern in `for (a, b) in` plus `iter.seq()` | n/a |
| shadowed_label | not portable | loop labels (shadowed label warnings) | n/a |
| break_in_condition_issue2713 | not portable | labeled `break` inside the loop condition block | n/a |
| break_in_condition_nested_issue2714 | not portable | labeled `break` inside a nested loop condition | n/a |
| macro_rules_for_loop_no_ice_issue2751 | not portable | `macro_rules!` | n/a |
