# mut_refs_slices_arrays.rs

30 cases: 5 ported, 25 not portable. Ported verdicts matching Verus: 1/5.

Most cases test evaluation order and resolution points of index places reached through `&mut` locals, block
expressions in indices, or slices of mutable references; Mojo has no mutable references in locals and no
block expressions. `&mut [T]` slices would be `Span[T, mut=True]`, which mojo2verus does not support; the
`List` stand-in is not enough where the cases need disjoint borrows of two elements, because Mojo's
exclusivity checker rejects two `mut` arguments that both go through `s[...]` (see slice_index_then_field_1).

| case | status | reason / notes | verdict match |
|---|---|---|---|
| slice_basic | ported (partial) | `&mut [u64]` -> `Span[mut=True, UInt64, _]`, `Box<[u64]>` -> owned `var x: List[UInt64]`, `&mut x[1]` -> `ref x_ref = x[1]`; tuple-of-`&mut [T]` functions, `ref mut` match bindings and struct-update omitted; expect fail 3 (of 8); gap (missing feature): "unsupported type `Span[mut=True, UInt64, _]`" | no |
| array_basic | not portable | mixes plain index assignment with `&mut x[i]` locals, `let ref mut`, `ref mut` match bindings, tuples of `&mut [T]` and `mut_ref_current`; the case cannot be ported as a whole | n/a |
| slice_overflow | ported (partial) | same mapping as slice_basic; expect fail 3 (of 7); gap (missing feature): "unsupported type `Span[mut=True, UInt64, _]`" | no |
| array_overflow | not portable | mixes plain index assignment with `&mut x[i]` locals, `let ref mut`, `ref mut` match bindings, tuples of `&mut [T]` and `mut_ref_current`; the case cannot be ported as a whole | n/a |
| idx_nonproph | not portable | `#[verifier::prophetic]` spec fn, Rust error on a proof-mode index assignment | n/a |
| control_flow_ordering | not portable | block expressions with side effects inside index expressions (`x[{a = 10*a + 2; 0}]`) / as assignment RHS; Mojo has no block expressions; `&mut` of an index place | n/a |
| control_flow_ordering2 | not portable | block expressions with side effects inside index expressions (`x[{a = 10*a + 2; 0}]`) / as assignment RHS; Mojo has no block expressions | n/a |
| control_flow_ordering3 | not portable | block expressions with side effects inside index expressions (`x[{a = 10*a + 2; 0}]`) / as assignment RHS; Mojo has no block expressions | n/a |
| control_flow_ordering4 | not portable | block expressions with side effects inside index expressions (`x[{a = 10*a + 2; 0}]`) / as assignment RHS; Mojo has no block expressions | n/a |
| control_flow_ordering5 | not portable | block expressions with side effects inside index expressions (`x[{a = 10*a + 2; 0}]`) / as assignment RHS; Mojo has no block expressions (with `loop {}` inside) | n/a |
| control_flow_ordering6 | not portable | `a[3] = loop { }` (`loop` as an expression of type `!`) | n/a |
| control_flow_ordering_overflow_error | not portable | block expressions with side effects inside index expressions (`x[{a = 10*a + 2; 0}]`) / as assignment RHS; Mojo has no block expressions; `&mut` of an index place | n/a |
| control_flow_ordering_rhs_first_resolution_inf | not portable | `&mut` locals and `has_resolved` with block-expression RHS | n/a |
| control_flow_ordering_rhs_first_resolution_inf_compound | not portable | same | n/a |
| array_of_mut_refs | not portable | `[&mut u64; 3]` | n/a |
| slice_of_mut_refs | not portable | `Box<[&mut u64]>` | n/a |
| slices_lib_first_last_mut | not portable | `first_mut`/`last_mut` returning `Option<&mut T>` | n/a |
| slices_lib_split_at | ported | no `split_at` in Mojo: `(a, b) = v.split_at(mid)` / `split_at_mut` -> `var a = v[:mid]; var b = v[mid:]` (two live mutable sub-Spans are accepted by Mojo and write through); `split_at(4)` fails at `v[:4]`; gap (missing feature): "keyword subscript or slice on List[UInt64]" | no |
| slices_assign_resolving_basic | not portable | `Box<[&mut u64]>`, `has_resolved` | n/a |
| mut_ref_to_slice_len_comparison | not portable | `final(a)` prophecy | n/a |
| mut_ref_unsizing_coercion | ported | `&mut [u64; 3]` -> `&mut [u64]` is a mutable `Span(a)` over the array; gap (missing feature): "unknown function `Span`" | no |
| slice_index_then_field_1 | not portable | `upd(&mut s[0].0, &mut s[0].1)`: Mojo rejects two `mut` arguments through `s[...]` ("aliasing values passed mutably"), even for disjoint fields/elements (legitimate difference: Mojo's exclusivity is per-origin, Rust's per-place) | n/a |
| slice_index_then_field_2 | not portable | same (and Verus runs it with `--no-lifetime`) | n/a |
| slice_index_then_field_3 | ported | `mut s: List[Tuple[...]]`; `upd(s[0][0], s[0][0])` rejected by Mojo's aliasing check, as by Rust's borrow checker | yes (reject) |
| mut_ref_temporary_cant_be_elided | not portable | re-seating a `&mut` local inside an index block expression | n/a |
| assignment_to_mut_ref_in_index | not portable | `&mut` local written in an index block expression | n/a |
| has_resolved_in_idx_expr | not portable | `has_resolved` of a `&mut` local in an index block expression | n/a |
| temporary_and_index_resolve_points1 | not portable | function returning `&mut A` used as an index base; `after_borrow` | n/a |
| temporary_and_index_resolve_points2 | not portable | same | n/a |
| temporary_and_index_resolve_points3 | not portable | same | n/a |
