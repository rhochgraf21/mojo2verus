# arrays.rs

31 cases: 20 ported (6 verdicts match), 11 not portable.

| case | status | reason / notes | verdict match |
|---|---|---|---|
| test_array_set_assign_op | ported | expect ok, got translate failure; gap (missing feature): augmented assignment to an element `ar[i] += v` is rejected; the index is read into `var k` first (Mojo rejects `ar[ar[0]] += 1` as aliasing) | no |
| test_array_set_assign_op_with_idx_side_effect | ported | expect ok, got translate failure; gap (missing feature): augmented assignment to an element `ar[i] += v` is rejected | no |
| test_array_set_assign_customized_op | not portable | custom `AddAssign` impl with `external_body` and `add_assign_req` spec (Rust operator-trait specs) | n/a |
| test_array_clone | ported | expect ok, got translate failure; gap (missing feature): `Array[T, N](fill=v)` constructor rejected (`Array` has no compile-time parameters) | no |
| test_array_set | ported | expect fail 1, got translate failure; gap (missing feature): `Array[T, N](fill=v)` constructor rejected (`Array` has no compile-time parameters) | no |
| test_array_set_wrong_type | ported | expect reject, got rejected at mojo; rejected by Mojo's compiler (UInt64 into a UInt8 array) | yes |
| test1 | ported | expect fail 3, got fail 3 | yes |
| test_recursion_checks_1 | not portable | `IMap` field and Verus datatype positivity check | n/a |
| test_recursion_checks_2 | not portable | `Box<[Foo; 1]>` recursive datatype well-foundedness (Verus check) | n/a |
| test_recursive_array_no_ground_variant | not portable | recursive `Box` datatype / `arbitrary()` (Verus check) | n/a |
| test_recursive_array_no_ground_variant_generic | not portable | recursive `Box` datatype (Verus check) | n/a |
| test_recursive_array_ground_variants | not portable | recursive enum through `[Box<Tree<N>>; N]`, `decreases_to!` | n/a |
| test_array_literals | ported | expect fail 4, got translate failure; gap (missing feature): `v in xs` on a List/Array in specs (only Dict/Set) | no |
| test_array_literals_lifetime | ported | expect reject, got rejected at mojo; rejected by Mojo's own compiler (`b` moved twice), as rustc rejects it | yes |
| test_array_literals_spec_fn_supported_1 | ported | expect ok, got verus failure; gap (translator bug): `@spec` returning an Array literal emits a Rust array `[3int, 4int, 5int]` for a `Seq<u64>` result (rustc type error) | no |
| test_array_literals_spec_fn_unsupported_2 | ported | expect ok, got ok | yes |
| test_array_index_generic | not portable | vstd `array_index` spec function; no Mojo counterpart | n/a |
| test_array_repeat | ported | expect fail 1, got translate failure; gap (missing feature): `Array[T, N](fill=v)` constructor rejected (`Array` has no compile-time parameters) | no |
| test_array_type_id | not portable | returns a `&'a [X; 75]` borrowed out of an `&Option` (lifetimes/references) | n/a |
| test_array_repeat_tracked | not portable | `tracked` mode | n/a |
| test_array_repeat_tracked_copy | not portable | `tracked` mode | n/a |
| test_array_repeat_non_copy_const | not portable | `exec const` of a non-Copy struct (Verus unsupported-feature message) | n/a |
| test_array_to_slice | ported | expect ok, got translate failure; gap (missing feature): `Span(...)` unknown to the translator; partial port (test4/test5 omitted); `test_array_to_slice__span.mojo` additionally ports test4 (spec fn over `Span[UInt8, _]` applied to an array), gap: "unsupported type `Span[UInt8, _]`" | no |
| test_array_for_loop | ported | expect ok, got ok | yes |
| test_array_equality_uses_view | ported | expect ok, got ok; generic over N; not instantiated, so only the signature is checked | yes |
| test_slice_ref_equals_array | ported | `&[u8]` -> `Span[UInt8, _]`; `left == right` with the Array implicitly converted to a Span; generic over N and not instantiated, so the runner reports a vacuous ok (not a match) | no |
| array_equals_slice_ref | ported | `Span(left) == right` (Mojo's `Array.__eq__` takes only an Array); generic over N, not instantiated (vacuous ok, not a match) | no |
| slice_equals_array_uses_view | ported | explicit `<[u8] as PartialEq<[u8; 11]>>::eq` -> `left.__eq__(Span(right))`; gap (missing feature): "unsupported type `Span[UInt8, _]`" | no |
| array_equals_slice_uses_view | ported | explicit `<[u8; 11] as PartialEq<[u8]>>::eq` -> `Span(left).__eq__(right)`; gap (missing feature): "unsupported type `Span[UInt8, _]`" | no |
| slice_ref_equals_array_ref_uses_view | ported | `left == right` (Array implicitly converted to Span); gap (missing feature): "unsupported type `Span[UInt8, _]`" | no |
| array_ref_equals_slice_ref_uses_view | ported | `Span(left) == right`; gap (missing feature): "unsupported type `Span[UInt8, _]`" | no |
