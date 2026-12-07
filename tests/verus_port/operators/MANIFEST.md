# operators.rs (20 cases: 4 ported, 16 not portable; 3/4 verdicts match)

| case | ported / not portable | reason or notes | verdict match |
|---|---|---|---|
| test_integer_using_trait_add | not portable | `call_requires`/`call_ensures` on `<T as Add>::add`, Rust operator traits | - |
| test_integer_trait_op_call_when_no_vstd | not portable | `external_trait_specification`, `assume_specification` | - |
| test_integer_op_different_from_generic_op_when_no_vstd_fails | not portable | same machinery | - |
| test_partial_eq_overload | not portable | `external_trait_specification`; refers to an undefined `c1` | - |
| test_cmp_usize_diff | not portable | `assume_specification` on `usize::eq` | - |
| test_trait_add | not portable | `external_trait_specification` | - |
| test_operator_overload | not portable | `SubSpecImpl` (operator precondition via spec impl) | - |
| test_call_operator_trait_method | not portable | `SubSpecImpl` | - |
| test_operator_not_implemented | ported | `==` on a struct without `__eq__` | yes (rejected by mojo build) |
| test_eq_overload | ported | `impl PartialEq` -> `__eq__` with `@ensures(not result)`; the `PartialEqSpecImpl` (obeys_eq_spec false) is dropped | yes |
| test_structural_eq | not portable | `#[derive(Structural)]` + `assume_specification` on `S::eq` | - |
| test_arith | not portable | Rust's truncating `%` (`-53 % 10 == -3`) has no Mojo operator (Mojo `%` floors); operator-trait method calls | - |
| test_arith_assign | not portable | generic `AddAssignSpec`, truncating `%=`/`rem_assign` | - |
| test_arith_assign_signed | not portable | truncating `%=`; eval-order tests through `*({ ...; &mut x }) /= { ... }` block expressions | - |
| test_add_overloaded_with_shared_refs_issue3061 | not portable | `Add` impls on `&F` | - |
| type_invariant_preserved_for_div_mod | ported | Rust `/` -> Mojo `/` (truncating); `%` -> Mojo `%` (floor; same range property) | yes |
| default_ne | ported | `!=` via the default `__ne__` of `Equatable` | NO: translator "`Foo` has no `__ne__`" — the trait's default `__ne__` is not modeled (missing feature; mojo build accepts it) |
| default_ne_with_spec_impl | not portable | `PartialEqSpecImpl` | - |
| default_ne_with_spec_impl2 | not portable | `PartialEqSpecImpl` | - |
| bare_ops_disallowed | not portable | `#[verus::internal]` attributes | - |
