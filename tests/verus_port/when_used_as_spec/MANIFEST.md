# when_used_as_spec.rs

16 cases: 2 ported, 14 not portable; 2/2 ported verdicts match Verus.

`#[verifier::when_used_as_spec(f)]` (an exec fn that stands for a *different* spec fn inside specs) has no
Mojo counterpart: mojo2verus's spec twins always make a pure function stand for itself.

| case | status | reason / notes | verdict match |
|---|---|---|---|
| test1 | not portable | `when_used_as_spec` attribute (spec use of `g` means `f`) | n/a |
| fail_exec_false | not portable | `when_used_as_spec` attribute | n/a |
| fail_different_typarg | not portable | `when_used_as_spec` well-formedness error | n/a |
| fail_different_arg | not portable | `when_used_as_spec` well-formedness error | n/a |
| fail_different_returns | not portable | `when_used_as_spec` well-formedness error | n/a |
| fail_not_exec | not portable | `when_used_as_spec` mode error | n/a |
| fail_not_spec | not portable | `when_used_as_spec` mode error | n/a |
| fail_missing | not portable | `when_used_as_spec` name-resolution error | n/a |
| fail_traits_decl | not portable | `when_used_as_spec` name-resolution error | n/a |
| test_traits | not portable | `when_used_as_spec` on trait methods / impls | n/a |
| test_traits2 | not portable | `when_used_as_spec` on a trait method with `returns` | n/a |
| vec_len_regression_issue212 | ported | `Vec<()>` -> `List[Unit]` (empty struct); `Vec::new()` -> `[]` (G19: `List[Unit]()` is rejected) | yes (ok) |
| visibility | not portable | module visibility of the `when_used_as_spec` target | n/a |
| allow_in_spec | ported | partial: `#[verifier::allow_in_spec]` -> automatic spec twin; the generic `generic<T>`/`arbitrary::<T>()` part with a diverging `loop { assume(false) }` branch omitted | yes (ok) |
| allow_in_spec_conflict | not portable | attribute conflict error | n/a |
| mut_ref_arg_not_supported | not portable | `when_used_as_spec` with `&mut` param error | n/a |
