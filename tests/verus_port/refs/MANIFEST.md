# refs.rs

37 cases: 29 ported, 8 not portable. Ported verdicts matching Verus: 22/29.

Mapping: `&T` argument -> plain argument (or `ref p: T` when the port takes a `ref` alias of it: a plain
register-passed scalar argument has no memory origin); `let b = &p` -> `ref b = p`; `&mut T` argument ->
`mut` argument with `old(x)` / final value in `@ensures`; `&mut self` -> `mut self`.

| case | status | reason / notes | verdict match |
|---|---|---|---|
| test_ref_0 | ported | by-value `p: int` -> `var p: Int` so `ref b = p` has an origin | yes |
| test_ref_1 | ported | `p: &u64` -> `ref p: UInt64` | yes |
| test_return_ref_0 | ported | `-> ref [p] UInt64`; GAP (missing feature): `ref [o]` return types unsupported (`unsupported: type expression result_type`) | no (expect ok, got translate failure) |
| test_return_ref_named_lifetime | ported | lifetime `'a` -> origin parameter `o: ImmOrigin`; same `ref` return gap | no (expect ok, got translate failure) |
| test_mut_ref_arg_exec | ported | | yes |
| test_mut_ref_arg_proof_fail | not portable | `Tracked<&mut int>` argument; Rust type mismatch on the `Tracked` wrapper | n/a |
| test_mut_ref_arg_proof_pass | not portable | `#[ignore]`d in Verus (tracked `&mut`) | n/a |
| test_mut_ref_arg_spec_in_spec | ported | `@spec` with a `mut` argument is rejected by the translator | yes (reject) |
| test_mut_ref_arg_spec_in_proof | ported | `@proof` with a `mut` argument is rejected by the translator (Verus: cannot mutate through a spec-mode `&mut`) | yes (reject) |
| test_mut_ref_unsupported_1 | not portable | `#[ignore]`d in Verus | n/a |
| test_mut_ref_arg_self_pass_1 | ported | | yes |
| test_mut_ref_arg_self_pass_2 | ported | | yes |
| test_mut_ref_arg_self_fail_1 | ported | | yes |
| test_mut_ref_arg_self_fail_2 | ported | | yes |
| test_mut_ref_arg_self_complex_pass | ported | | yes |
| test_mut_ref_arg_self_spec | ported | `#[verifier::spec]` struct attribute dropped; `@spec def add1(mut self)` rejected | yes (reject) |
| test_mut_ref_generic_1 | ported | | yes |
| test_mut_ref_old_shadow | ported | rejected by Mojo (redefinition of the argument `a`) rather than by rustc (`old` of a bool); both reject | yes (reject) |
| test_mut_ref_typing_invariant | ported | | yes |
| test_mut_ref_forward | ported | | yes |
| test_mut_ref_trigger_0 | ported | `external_body` struct -> fieldless struct, `external_body` spec fn -> unrevealed `@opaque` spec method; GAP (bug): a spec method called on a `mut` argument in `@ensures` is emitted as `A::index((*(*final(a))), ..)` / `A::index(old(a), ..)` -> rustc E0614/E0308 | no (expect ok, got verus failure) |
| test_mut_ref_old_trigger | ported | | yes |
| test_mut_ref_shadow | not portable | same-scope shadowing `let h = 5; let mut h = 6;` (Mojo: invalid redefinition) | n/a |
| test_regression_115_mut_ref_pattern_case_1 | not portable | old `code!` syntax with a proof-mode `&mut int` parameter of an `external_body` proof fn; Mojo proof fns take no `mut` arguments | n/a |
| test_regression_115_mut_ref_pattern_case_2 | ported | unused ghost parameter `x: int` of `bar` dropped (no ghost parameters on Mojo exec fns) | yes |
| test_regression_115_mut_ref_eval_order | ported | struct-update `..same_foo(foo)` -> field expression first, then the base once | yes |
| test_mut_ref_field_pass_1 | ported | `add1(s.a, s.b)`: disjoint field `mut` arguments | yes |
| test_mut_ref_field_pass_2 | ported | generic struct `S[A]` | yes |
| test_mut_ref_field_and_update_pass | ported | `s.a = add1(s.a)` | yes |
| deref_allowed_but_must_be_declared | not portable | user `Deref` impl / auto-deref coercion | n/a |
| deref_vec_ok | ported | `as_slice()` -> `Span(v)`, `deref()` -> `v[:]`, deref coercion -> implicit List->Span conversion in a typed `var s2: Span[UInt8, origin_of(v)] = v`; `v.iter()` -> `iter(v)`; `test1`'s by-value `Vec` is read-only (spans of an owned Mojo arg are mutable borrows that invalidate each other); gap (missing feature): "unsupported: type expression" (`origin_of` in a Span type) | no |
| deref_vec_fails | ported | same mapping as deref_vec_ok; gap (missing feature): "unsupported: type expression" | no |
| deref_vec_alone1 | ported | implicit List->Span conversion in a typed declaration; gap (missing feature): "unsupported: type expression" | no |
| deref_vec_alone2 | ported | `v.iter()` -> `iter(v)`; gap (missing feature): "unknown function `iter`" | no |
| mutref_arg_ref_unsupported | not portable | `&mut &u8` (mutable reference to a reference) | n/a |
| mut_ref_coerce_to_ref_with_old_issue671 | ported | `&u32` spec params -> plain params | yes |
| test_overloaded_deref | not portable | `Deref` trait, `external_trait_specification`, `when_used_as_spec` | n/a |
