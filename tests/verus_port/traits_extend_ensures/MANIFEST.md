# traits_extend_ensures.rs

47 cases: 6 ported, 41 not portable; 3/6 ported verdicts match Verus.

| case | status | reason / notes | verdict match |
|---|---|---|---|
| test_basic | ported |  | yes (expect fail 2, got fail 2) |
| test_basic2 | ported |  | yes (expect fail 2, got fail 2) |
| test_renaming | ported | gap (bug): spec twin of a static method is referenced without `Self::` (`m2v_spec_<f>` not found); also trait specs are inherited by parameter name, not position (see traits.rs trait_argument_names_*) | no (expect fail 4, got verus failure) |
| test_basic_generic | ported | gap (bug): spec twin of a static method is referenced without `Self::` (`m2v_spec_<f>` not found) (generic static method instance) | no (expect ok, got verus failure) |
| test_basic_generic2 | not portable | trait type parameters (`trait Tr<Y, Z>`); Mojo 1.2 traits take no parameters | n/a |
| test_basic_proof_mode | ported | gap (bug): erasing `@spec`/`@proof` methods leaves an empty trait/struct body, so `mojo build` fails | no (expect fail 2, got mojo failure) |
| test_spec_mode_fail | ported | verdict matches only because of the empty-body erasure bug (gap (bug): erasing `@spec`/`@proof` methods leaves an empty trait/struct body, so `mojo build` fails); the translator does not itself reject `@ensures` on `@spec` | yes (expect reject, got rejected at mojo) |
| test_trait_arg | not portable | trait type parameter `T<A>` | n/a |
| test_trait_arg2 | not portable | trait type parameter `Tr<B>` | n/a |
| test_trait_arg3 | not portable | trait type parameter `Tr<B: Compare>` and `impl Compare for u8` | n/a |
| test_trait_arg4 | not portable | trait type parameter `Tr<B: Compare>` | n/a |
| test_disallow_default_ensures1 | not portable | `default_ensures` placement rule | n/a |
| test_disallow_default_ensures2 | not portable | `default_ensures` placement rule | n/a |
| test_disallow_default_ensures3 | not portable | `default_ensures` placement rule | n/a |
| test_disallow_default_ensures4 | not portable | `default_ensures` placement rule | n/a |
| test_disallow_default_ensures5 | not portable | `default_ensures` placement rule | n/a |
| test_disallow_default_ensures6 | not portable | `default_ensures` placement rule | n/a |
| test_default_ensures1 | not portable | `default_ensures` (Verus-only clause) | n/a |
| test_default_ensures_ret_val_collision | not portable | `default_ensures` | n/a |
| test_default_ensures2 | not portable | `default_ensures` | n/a |
| test_default_ensures3 | not portable | `default_ensures` and `call_ensures` | n/a |
| test_default_ensures_extern_impl | not portable | `#[verifier::external]` impl | n/a |
| test_default_ensures_extern1 | not portable | `external_trait_specification`, `default_ensures`, `assume_specification` | n/a |
| test_default_ensures_extern2 | not portable | `external_trait_specification`, `default_ensures`, `call_ensures` | n/a |
| test_default_ensures_inner_typ_params | not portable | `default_ensures` and trait type parameters | n/a |
| test_impls_cannot_extend_spec_trait_decl_only1 | not portable | `#[verifier::impls_cannot_extend_spec]` attribute rules | n/a |
| test_impls_cannot_extend_spec_trait_decl_only2 | not portable | `#[verifier::impls_cannot_extend_spec]` attribute rules | n/a |
| test_impls_cannot_extend_spec_no_spec | not portable | `#[verifier::impls_cannot_extend_spec]` attribute rules | n/a |
| test_impls_cannot_extend_spec_no_proof | not portable | `#[verifier::impls_cannot_extend_spec]` attribute rules | n/a |
| test_impls_cannot_extend_spec_no_add_ensures | not portable | `#[verifier::impls_cannot_extend_spec]` attribute rules | n/a |
| test_impls_cannot_extend_spec_no_default_ensures | not portable | `#[verifier::impls_cannot_extend_spec]` attribute rules | n/a |
| test_impls_cannot_extend_spec_allow_self_bound | not portable | `#[verifier::impls_cannot_extend_spec]` attribute | n/a |
| test_impls_cannot_extend_spec_cycle1 | not portable | `#[verifier::impls_cannot_extend_spec]` attribute rules | n/a |
| test_impls_cannot_extend_spec_cycle2 | not portable | `#[verifier::impls_cannot_extend_spec]` attribute rules | n/a |
| test_impls_cannot_extend_spec_cycle3 | not portable | `#[verifier::impls_cannot_extend_spec]` attribute rules | n/a |
| test_impls_cannot_extend_spec_cycle4 | not portable | `#[verifier::impls_cannot_extend_spec]` attribute rules | n/a |
| test_impls_cannot_extend_spec_cycle1b | not portable | `#[verifier::impls_cannot_extend_spec]` attribute rules | n/a |
| test_impls_cannot_extend_spec_cycle2b | not portable | `#[verifier::impls_cannot_extend_spec]` attribute rules | n/a |
| test_impls_cannot_extend_spec_cycle3b | not portable | `#[verifier::impls_cannot_extend_spec]` attribute rules | n/a |
| test_impls_cannot_extend_spec_cycle4b | not portable | `#[verifier::impls_cannot_extend_spec]` attribute rules | n/a |
| test_impls_cannot_extend_spec_example | not portable | `#[verifier::impls_cannot_extend_spec]` attribute | n/a |
| test_impls_cannot_extend_spec_bad1 | not portable | `#[verifier::impls_cannot_extend_spec]` attribute rules | n/a |
| test_impls_cannot_extend_spec_bad2 | not portable | `#[verifier::impls_cannot_extend_spec]` attribute rules | n/a |
| test_impls_cannot_extend_spec_bad3 | not portable | `#[verifier::impls_cannot_extend_spec]` attribute rules | n/a |
| test_impls_cannot_extend_spec_bad4 | not portable | `#[verifier::impls_cannot_extend_spec]` attribute rules | n/a |
| test_impls_cannot_extend_spec_bad5 | not portable | `#[verifier::impls_cannot_extend_spec]` attribute rules | n/a |
| test_impls_cannot_extend_spec_bad6 | not portable | `#[verifier::impls_cannot_extend_spec]` attribute rules | n/a |
