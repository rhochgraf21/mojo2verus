# closures.rs

12 cases: 5 ported, 7 not portable; 0/5 ported verdicts match Verus.

| case | status | reason / notes | verdict match |
|---|---|---|---|
| test1 | not portable | mixes spec closures over generic `A`, `spec_fn` struct fields and `nat`-refined closure types (no Mojo counterpart for spec-function values in structs or generic spec lambdas) | n/a |
| test1_fails1 | ported | gap (missing): function-typed parameters of `@spec`/`@proof` functions (`spec_fn`) are unsupported | no (expect fail 1, got translate failure) |
| test1_fails2 | not portable | generic proof fn over an unconstrained type `A` with no instantiation (spec closures over `A`, `equal`) | n/a |
| test1_fails3 | ported | gap (missing): function-typed parameters of `@spec`/`@proof` functions (`spec_fn`) are unsupported | no (expect fail 1, got translate failure) |
| test1_fails4 | ported | gap (missing): spec lambdas as values (`lambda outside forall()/exists()`) | no (expect fail 1, got translate failure) |
| test1_fails5 | ported | gap (missing): function-typed parameters of `@spec`/`@proof` functions (`spec_fn`) are unsupported | no (expect fail 1, got translate failure) |
| spec_fn_lambda_parameter_type_soundness_3010 | not portable | extensional equality `=~=` of spec closures at refinement types (`nat`) | n/a |
| spec_fn_lambda_parameter_type_quantifier_soundness_3010 | not portable | quantification over `spec_fn(nat) -> bool` values and closure equality | n/a |
| spec_fn_lambda_parameter_type_valid_3010 | not portable | spec functions returning closures, `=~=` of closures, generic `A` | n/a |
| spec_fn_lambda_parameter_type_integer_trait_3010 | not portable | `Integer` trait bound on closure parameter types, closure equality | n/a |
| test_fn_spec_type | ported | gap (missing): function-typed parameters of `@spec`/`@proof` functions (`spec_fn`) are unsupported | no (expect ok, got translate failure) |
| return_in_closure | not portable | `return` inside a spec closure (Mojo lambdas are single expressions) | n/a |
