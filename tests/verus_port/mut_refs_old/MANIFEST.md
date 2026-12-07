# mut_refs_old.rs

27 cases: 11 ported, 16 not portable. Ported verdicts matching Verus: 10/11.

Mapping: `x: &mut u64` -> `mut x: UInt64`; `*old(x)` -> `old(x)`, `*x` / `*final(x)` -> `x`. A tuple of
mutable references `x: (&mut u64, &mut u64)` -> two `mut` arguments `x0`, `x1`. `assert(e) by { }` ->
`prove(e)`; `assert forall|z| A implies B by { }` -> `prove(forall(Bool, lambda z: implies(A, B)))`;
`returns e` -> `@ensures(result == e)`.

| case | status | reason / notes | verdict match |
|---|---|---|---|
| old_in_body | ported | tuple-of-`&mut` param split into two `mut` args | yes |
| old_in_closure_body | ported | nested `def`s with `mut` args | yes |
| old_in_spec_fn | ported | `@spec` with `mut` arg rejected by the translator | yes (reject) |
| old_in_spec_fn_sig | ported | same | yes (reject) |
| old_of_spec_closure_param | not portable | spec closure with a `&mut` parameter | n/a |
| old_of_local | not portable | `&mut` local (`let x_ref = &mut x`) | n/a |
| postcondition_missing_old | not portable | Verus rejects an un-disambiguated `*x` in `ensures`; in Mojo `x` in `@ensures` unambiguously means the final value (legitimate difference) | n/a |
| postcondition_missing_old_async_fn | not portable | same (async) | n/a |
| postcondition_missing_old_closure | not portable | same (closure) | n/a |
| postcondition_missing_old_for_return_is_ok | not portable | returns a `&mut u64` (`*final(y)` of a returned mutable reference) | n/a |
| postcondition_missing_old_for_tuple | not portable | same ambiguity check as postcondition_missing_old | n/a |
| postcondition_old_fin_tuple_ok | ported | tuple-of-`&mut` param split | yes |
| postcondition_old_fin_tuple_ok_2 | not portable | Rust type error on `*old(x).1` for a tuple of references | n/a |
| old_containing_fin | not portable | `old(final(x))` (prophecy `final`) | n/a |
| fin_containing_old | not portable | `final(old(x))` (prophecy `final` of an `old` reference) | n/a |
| nested_mut_refs | not portable | `&mut &mut u64`, `&'static mut` return, `mut_ref_future` | n/a |
| test_assert_by | ported | | yes |
| test_assert_forall | ported | `Bool` binder | yes |
| test_assert_nonlinear | ported | rejected at the Verus stage (`old` in a `nonlinear_arith` assert) as in Verus | yes (reject) |
| old_in_closure_referring_to_outer_param | ported | closure captures -> `{var x}` (Verus' closure sees a snapshot taken at creation; with a by-reference `{x}` capture mojo2verus reads `x` at call time and test3 verifies, matching Mojo's semantics but not Verus'); GAP (missing feature): `old(x)` of the enclosing function's `mut` argument inside a nested def ("old() applies to `mut` arguments"); without `test` the remainder gives Verus' fail 1 | no (expect fail 1, got translate failure) |
| unwrap_params | not portable | `Tracked<&mut Ghost<int>>` | n/a |
| mutable_param_used_in_opens_invariants | not portable | `opens_invariants` | n/a |
| mutable_param_used_in_opens_invariants2 | not portable | `opens_invariants` | n/a |
| mutable_param_used_in_opens_invariants3 | not portable | local invariants | n/a |
| mutable_param_used_in_decreases | ported | | yes |
| mutable_param_used_in_returns | ported | | yes |
| mutable_param_used_in_unwind_spec | not portable | `no_unwind when` | n/a |
