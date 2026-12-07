# slices.rs

51 cases: 21 ported (1 verdicts match), 30 not portable.

| case | status | reason / notes | verdict match |
|---|---|---|---|
| test1 | ported | `&[T]`/`&mut [T]` -> `List[T]` args, `slice_index_get` -> `__getitem__`, `is_empty` -> `not x`; gap (missing feature): explicit `s.__getitem__(i)` -> "List.__getitem__ is not modeled" (exec slicing `s[a:b]` would follow); also: the uninstantiated generic fns `foo_generic3[T]`/`foo_generic3_index[T]`/`test_is_empty[T]` would be dropped by monomorphization (their FAILS lines would go unchecked, see sets/test_len_fails) | no |
| test_recursion_checks | not portable | datatype positivity check (`Box<[IMap<Foo, int>]>`) | n/a |
| test_slice_iter | ported | `for x in it: sl.iter()` -> `for x in sl`, `it.index()` -> `loop_index()`; gap (missing feature): spec list literal in an invariant typed as an Array ("comparing Seq[UInt32] with Array[int, 3]") | no |
| test_slice_chunks | not portable | `chunks(4)` iterator and `IteratorSpec::remaining` | n/a |
| test_slices_arrays_extensionality | ported | List / Array spec `==` | yes |
| test_slice_index | ported | `*s.index(i)` -> `s.__getitem__(i)`, `&s[a..b]`/`s.index(a..b)` -> `s[a:b]` (Mojo's contiguous slice aborts out of bounds like Rust); gap (missing feature): explicit `s.__getitem__(i)` -> "List.__getitem__ is not modeled" (exec slicing `s[a:b]` would follow) | no |
| test_slice_index_range_to | ported | gap (missing feature): exec List slicing `s[a:b]` (Span) -> "keyword subscript or slice on List[UInt8]" | no |
| test_slice_index_range_from | ported | gap (missing feature): exec List slicing `s[a:b]` (Span) -> "keyword subscript or slice on List[UInt8]" | no |
| test_slice_index_range_to_inclusive | ported | `..=b` -> `:b + 1` (no inclusive slices in Mojo); gap (missing feature): exec List slicing `s[a:b]` (Span) -> "keyword subscript or slice on List[UInt8]" | no |
| test_slice_index_range_full | ported | `&s[..]` -> `s[:]`; gap (missing feature): exec List slicing `s[a:b]` (Span) -> "keyword subscript or slice on List[UInt8]" | no |
| test_slice_index_range_inclusive | ported | `a..=b` -> `a:b + 1`; gap (missing feature): exec List slicing `s[a:b]` (Span) -> "keyword subscript or slice on List[UInt8]" | no |
| test_slice_get_ranges | not portable | `slice.get(range) -> Option<&[T]>` (checked slicing) has no Mojo counterpart | n/a |
| test_slice_index_mut_ranges | ported | `&mut s[a..b]` -> `var sub = s[a:b]` (Mojo's Span aliases `s` mutably; checked with `mojo run`); gap (missing feature): exec List slicing `s[a:b]` (Span) -> "keyword subscript or slice on List[UInt8]" | no |
| test_slice_index_mut_ranges_fails | ported | gap (missing feature): exec List slicing `s[a:b]` (Span) -> "keyword subscript or slice on List[UInt8]" | no |
| test_slice_index_mut_range_writeback | ported | `old(s)@.update(i, x).update(j, y)` (no Seq `update` in the DSL) stated pointwise in `@ensures`; gap (missing feature): exec List slicing `s[a:b]` (Span) -> "keyword subscript or slice on List[UInt8]" | no |
| test_slice_index_mut_range_writeback_fails | ported | gap (missing feature): exec List slicing `s[a:b]` (Span) -> "keyword subscript or slice on List[UInt8]" | no |
| test_array_index | ported | `&[u8; 5]` -> `Array[UInt8, 5]`; gap (missing feature): `a.__getitem__(i)` -> "method call on Array[UInt8, 5]" (Array slicing would follow) | no |
| test_vec_index | ported | `&Vec<u8>` -> `List[UInt8]`; gap (missing feature): explicit `s.__getitem__(i)` -> "List.__getitem__ is not modeled" (exec slicing `s[a:b]` would follow) | no |
| test_other_index | not portable | `Arc<Vec<u8>>`, generic `Deref`/`Index` trait bounds | n/a |
| test_copy_from_slice | ported | `dst.copy_from_slice(src)` -> `Span(dst).copy_from(Span(src))`; gap (missing feature): "unknown function `Span`" | no |
| test_copy_within_range | not portable | `copy_within` has no Mojo List/Span counterpart | n/a |
| test_copy_within_range_from | not portable | `copy_within` | n/a |
| test_copy_within_full | not portable | `copy_within` | n/a |
| test_copy_within_out_of_bounds_fails | not portable | `copy_within` | n/a |
| test_copy_within_src_out_of_bounds_fails | not portable | `copy_within` | n/a |
| test_copy_within_malformed_range_fails | not portable | `copy_within` | n/a |
| test_copy_from_slice_len_mismatch_fails | ported | gap: "unknown function `Span`" | no |
| test_copy_within_range_inclusive | not portable | `copy_within`, inclusive range | n/a |
| test_copy_within_range_to | not portable | `copy_within` | n/a |
| test_copy_within_range_to_inclusive | not portable | `copy_within` | n/a |
| test_copy_within_bound_tuple | not portable | `copy_within`, `Bound` tuples | n/a |
| test_copy_within_user_range_bounds_3176 | not portable | user `RangeBounds` impl + `RangeBoundsSpecImpl` | n/a |
| test_copy_within_user_range_bounds_ok_3176 | not portable | user `RangeBounds` impl | n/a |
| test_range_start_end_bound | not portable | `RangeBounds::start_bound`/`end_bound`, `Bound` | n/a |
| test_range_inclusive_end_bound_exhausted | not portable | `RangeInclusive` exhaustion, `Bound` | n/a |
| test_slice_range_end_treats_exhausted_range_as_excluded | not portable | vstd `slice_range_end`, `RangeInclusiveView` | n/a |
| test_range_inclusive_is_empty | not portable | `RangeInclusive::is_empty` after `next()` (no inclusive ranges in Mojo) | n/a |
| test_spec_range_inclusive_is_empty_inverted_range | not portable | `RangeInclusiveView` spec | n/a |
| test_range_inclusive_start_end_bound | not portable | `RangeInclusive` `end_bound`, `matches!` | n/a |
| test_split_at_checked | not portable | `split_at_checked` has no Mojo counterpart | n/a |
| test_slice_starts_with | not portable | slice `starts_with` (Mojo List/Span have no `startswith`) | n/a |
| test_slice_starts_with_asymmetric_eq | not portable | user `PartialEq` impl + `PartialEqSpecImpl`, `starts_with` | n/a |
| test_slice_ends_with | not portable | slice `ends_with` (no Mojo counterpart) | n/a |
| test_slice_ends_with_asymmetric_eq | not portable | user `PartialEq` impl, `ends_with` | n/a |
| slice_equality_uses_view | ported | exec List `==`; gap (missing feature): "`==` on List[UInt8] in executable code" | no |
| slice_inequality_uses_view | ported | exec List `!=`; gap: "`!=` on List[UInt8] in executable code" | no |
| slice_equality_uses_element_eq_spec | not portable | heterogeneous `PartialEq<Right> for Left` with `PartialEqSpecImpl` | n/a |
| test_slice_contains | ported | `values.contains(&x)` -> `x in values`; gap (missing feature / incompleteness): `prove(2 in values)` for a list literal fails in Verus (no witness for `Seq::contains`) | no |
| test_slice_reverse | ported | `s.reverse()`; gap: spec list literal in `@requires` typed as an Array ("comparing Seq[UInt8] with Array[int, 3]") | no |
| test_range_inclusive_exhausted_iter | not portable | `RangeInclusive` `remaining()`, `start_bound()` after exhaustion | n/a |
| test_slice_index_exhausted_range_inclusive | not portable | generic `I: Iterator` advance of a `RangeInclusive`, `Bound` matching, `get(range)` | n/a |

## Span variants

The ports above were written before Span support existed, so they take `List[T]` arguments for `&[T]`.
Each case below has a second port, `<case>__span.mojo`, that follows the Span mapping. `&[T]` becomes
`Span[T, _]` and `&mut [T]` becomes `Span[mut=True, T, _]`. A slice literal `&[..]` becomes a `Span` over a
local list, and `Vec::as_slice()` becomes `Span(v)`. `s@` is the span itself, and `old(s)` reads the
contents of the `Span[mut=True]` on entry. The Verus verdict is the same as for the List port. All of
these are currently translate failures, all from the same missing feature: Span types or the `Span(...)`
constructor are not translated ("unsupported type `Span[...]`" / "unknown function `Span`").

| case | Span port | verdict match |
|---|---|---|
| test1 | test1__span.mojo (fail 7; `foo2`/`foo_generic2` pass `Span(x)` for `x.as_slice()`) | no |
| test_slice_iter | test_slice_iter__span.mojo | no |
| test_slices_arrays_extensionality | test_slices_arrays_extensionality__span.mojo | no |
| test_slice_index | test_slice_index__span.mojo (fail 8) | no |
| test_slice_index_range_to | test_slice_index_range_to__span.mojo (fail 4) | no |
| test_slice_index_range_from | test_slice_index_range_from__span.mojo (fail 2) | no |
| test_slice_index_range_to_inclusive | test_slice_index_range_to_inclusive__span.mojo (fail 2) | no |
| test_slice_index_range_full | test_slice_index_range_full__span.mojo (fail 1) | no |
| test_slice_index_range_inclusive | test_slice_index_range_inclusive__span.mojo (fail 2) | no |
| test_slice_index_mut_ranges | test_slice_index_mut_ranges__span.mojo | no |
| test_slice_index_mut_ranges_fails | test_slice_index_mut_ranges_fails__span.mojo (fail 2) | no |
| test_slice_index_mut_range_writeback | test_slice_index_mut_range_writeback__span.mojo | no |
| test_slice_index_mut_range_writeback_fails | test_slice_index_mut_range_writeback_fails__span.mojo (fail 1) | no |
| test_copy_from_slice | test_copy_from_slice__span.mojo (`dst.copy_from(src)`) | no |
| test_copy_from_slice_len_mismatch_fails | test_copy_from_slice_len_mismatch_fails__span.mojo (fail 1) | no |
| test_slice_contains | test_slice_contains__span.mojo | no |
| test_slice_reverse | test_slice_reverse__span.mojo (`Span.reverse()`) | no |
| slice_equality_uses_view | slice_equality_uses_view__span.mojo | no |
| slice_inequality_uses_view | slice_inequality_uses_view__span.mojo | no |

`test_array_index` and `test_vec_index` have no `&[T]` arguments, so they get no Span variant. The cases
marked not portable above are still not portable with Span: Mojo's Span has no `get(range)`,
`copy_within`, `split_at_checked`, `starts_with`/`ends_with` or `chunks`, and the `Range*`/`Bound` cases
do not depend on slices.
