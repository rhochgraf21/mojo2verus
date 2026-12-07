# opaque_reveal.rs

| case | status | reason / notes | verdict match |
|---|---|---|---|
| trait_fn_free_fn_nogeneric | not portable | `hide`, trait-qualified reveal path `<A as Tr>::afunction` | n/a |
| trait_fn_inherent_fn_nogeneric | not portable | `hide`, `<A as Tr>::` path | n/a |
| trait_fn_inherent_fn_self_nogeneric | not portable | `<Self as Tr>::` path error | n/a |
| trait_fn_trait_fn_nogeneric | not portable | opaque spec fn in a trait impl, `<A as Tr>::` path | n/a |
| trait_fn_free_fn_generic_1 | not portable | `hide`, `<A<_> as Tr<_>>::` path | n/a |
| trait_fn_free_fn_generic_2 | not portable | `hide`, `<A as Tr>::` path | n/a |
| trait_fn_inherent_fn_generic | not portable | `hide`, `<A as Tr>::` path | n/a |
| trait_fn_inherent_fn_self_generic | not portable | `<Self as Tr>::` path error | n/a |
| trait_fn_trait_fn_generic | not portable | opaque spec fn in a trait impl | n/a |
| trait_fn_free_fn_expanded_invalid_1 | not portable | raw expanded Verus macro internals | n/a |
| struct_fn_free_fn_1 | not portable | `A::<_>::afunction` wildcard type argument has no Mojo counterpart (otherwise identical to struct_fn_free_fn_2) | n/a |
| struct_fn_free_fn_2 | ported | `reveal(A.afunction)` | **no** — missing feature: `reveal()` of a method (`reveal() takes a function name`); after that, a spec-method call on a generic struct is emitted as `A__u64::afunction((*a))` against `&self` (rustc E0308) |
| struct_fn_free_fn_3_incorrect_type | ported | `reveal(A[UInt].afunction)` (Verus warns, ok) | **no** — missing feature: `reveal()` of a method (`reveal() takes a function name`) |
| mod_invalid_1 | not portable | `reveal` of a Rust module | n/a |
| struct_fn_free_fn_4_not_found | ported | `reveal(A.wrong)` | yes (rejected at translate: `reveal()` takes a function name) |
| across_modules_and_use | not portable | Rust modules / `use` | n/a |
| across_crates | not portable | `reveal_with_fuel(Seq::filter, 3)` of a vstd function, `seq![]` literals | n/a |
| trailing_commas | not portable | `hide` and Rust trailing-comma syntax | n/a |
| regression_704_impl_arg | not portable | `impl X` argument with a trait implemented for `int` | n/a |
| regression_907_reveal_u64_1 | not portable | trait spec fn, `<T as Tau>::` path | n/a |
| regression_907_reveal_u64_2 | not portable | trait impl for `u64`, `<u64 as Tau>::` path | n/a |
| regression_925_reveal_loop_1 | not portable | `#[ignore]`d; opaque `const`, fn-level `by (nonlinear_arith)` | n/a |
| regression_925_reveal_loop_2 | not portable | `#[ignore]`d; `while ... ensures` loop ensures with break | n/a |
| no_broadcast_use_as_reveal_1 | not portable | `#[ignore]`d; `broadcast use` | n/a |
| no_broadcast_use_as_reveal_2 | not portable | `#[ignore]`d; modules, `broadcast use` | n/a |
| reveal_closed_error | not portable | modules and `closed` visibility | n/a |
| reveal_closed_not_error | not portable | modules and `closed` visibility | n/a |
| reveal_function_that_isnt_recursive_but_has_decreases_issue644 | ported | `prove(e, by=reveal_with_fuel(pow2, 3))` | yes (but for the wrong reason: rejected at translate, `reveal_with_fuel` unknown) |
