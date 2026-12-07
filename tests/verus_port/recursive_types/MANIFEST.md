# recursive_types.rs

28 cases: 0 ported, 28 not portable.

The file tests Verus's datatype positivity / well-foundedness checks: recursive enums through `Box`, `Rc`,
`Vec`, slices and arrays (`test1`..`test4`, `test1_ok`..`test3_fails`, `test_slice_array` with
`decreases_to!`), `#[verifier::reject_recursive_types]` / `accept_recursive_types` /
`reject_recursive_types_in_ground_variants` attributes on (external_body) generic datatypes (`test5_*`,
`type_argument_in_nested_negative_position`, `no_ground_variant*`, `reject_recursive_types_ill_formed*`),
`spec_fn` in negative positions (`fnspec_positivity`), lifetimes (`lifetimes_no_positivity`), and recursion
through `Set`/`Map`/`ISet`/`IMap` (`test_recursive_*`). Mojo structs cannot be recursive without heap
pointers (`OwnedPointer`/`ArcPointer`, not modeled by mojo2verus), and none of the attributes, lifetimes or
spec-only types has a Mojo counterpart.

Cases: test1, test2, test3, test4, test1_ok, test1_fails, test2_ok, test2_fails, test3_ok, test3_fails, test5_ok,
test5_fails1, test5_fails2, test5_fails3, lifetimes_no_positivity, fnspec_positivity,
type_argument_in_nested_negative_position, no_ground_variant1, no_ground_variant2,
no_ground_variant_via_generics1, no_ground_variant_via_generics2, reject_recursive_types_ill_formed1,
reject_recursive_types_ill_formed2, test_recursive_set_map_ok, test_recursive_iset_bad, test_recursive_imap_bad,
test_recursive_set_imap_bad, test_slice_array — all not portable (n/a).
