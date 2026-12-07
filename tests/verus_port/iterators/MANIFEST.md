# iterators.rs

34 cases: 3 ported (0 verdicts match), 31 not portable.

| case | status | reason / notes | verdict match |
|---|---|---|---|
| all_works | not portable | `Iterator::all` with a spec'd closure and `remaining()` of a consumed iterator; Mojo's `all()` takes no predicate | n/a |
| any_works | not portable | `Iterator::any` with a predicate (no Mojo counterpart) | n/a |
| chars_next_falls_back_to_iterator_spec | not portable | `str::chars()` iterator over a `Seq<char>` view; Mojo String specs are bytes (codepoint iteration not modeled) | n/a |
| collect_works | not portable | `into_iter().collect()`, `rev()` adaptors | n/a |
| collect_without_into_iter_does_not_imply_none | not portable | user `FromIterator`/`IteratorSpecImpl`, prophecy (`ProphecyGhost`, tracked) | n/a |
| collect_user_from_iterator_does_not_imply_none | not portable | prophetic iterator specs, user `FromIterator` | n/a |
| collect_one_next_does_not_imply_none | not portable | prophetic iterator specs, user `FromIterator` | n/a |
| collect_adaptors_do_not_imply_none | not portable | prophetic iterator specs; `skip`/`map`/`zip`/`&mut` adaptors | n/a |
| collect_vec_of_other_item_type_does_not_imply_none | not portable | `FromIterator` impl for `Vec`, prophecy | n/a |
| collect_overridden_fold_does_not_imply_none | not portable | overridden `Iterator::fold`, prophecy | n/a |
| collect_adaptors_are_complete | not portable | `map`/`filter` adaptors with closure specs, `collect`/`from_iter` | n/a |
| from_iter_must_establish_claimed_termination | not portable | `FromIteratorSpecImpl` | n/a |
| collect_with_early_return_works | not portable | prophetic iterators, `take`, `FromIterator` | n/a |
| from_iter_works | not portable | `Vec::from_iter`, `zip`, `&mut` iterator | n/a |
| from_iter_requires_iterator_laws | not portable | `IteratorSpecImpl` laws | n/a |
| from_iter_witness_is_prophetic | not portable | prophecy/tracked mode check | n/a |
| from_iter_into_iterator_can_vary | not portable | external `IntoIterator` impl with atomics | n/a |
| filter_works | not portable | `filter` adaptor in a `for` loop with `it.seq()` invariants | n/a |
| find_works | not portable | `Iterator::find` with a closure | n/a |
| find_map_works | not portable | `find_map`, `remaining()` | n/a |
| map_works | not portable | `iter().map(closure with requires/ensures)` iterated by `for` | n/a |
| mut_ref_forwarding | not portable | generic `I: Iterator`, prophetic laws, `final` | n/a |
| position_works | not portable | `Iterator::position` | n/a |
| range_works | ported | `for i in iter: 0..4` -> `for i in range(4)`, `iter.index()` -> `loop_index()`; gap (missing feature): "loop_index() outside a `for x in xs` loop" (not available for `range` loops) | no |
| range_inclusive_works | ported | `0..=4` -> `range(0, 4 + 1)`; same `loop_index()` gap | no |
| range_custom_step_model | not portable | user `core::iter::Step` impl and `StepSpecImpl` | n/a |
| range_custom_step_next_not_deterministic | not portable | user `Step` impl, atomics | n/a |
| range_primitive_step_specs | not portable | `macro_rules!`; Range iterator spec API (`remaining`, `decrease`, `peek`, `start`/`end` fields, manual `next()`) | n/a |
| skip_works | not portable | `skip` adaptor, `collect`, `rev` | n/a |
| take_works | not portable | `take` adaptor, `collect`, `rev` | n/a |
| take_skip | not portable | `take`/`skip` adaptors, `remaining()` | n/a |
| vec_iter_mut_works | ported | `for x in v.iter_mut() { *x = 0 }` -> `for ref x in v: x = 0`; the prophetic `final(it.seq()[i])` invariant stated about `v[i]` for `i < loop_index()`; gap (missing feature): spec comparison of a List with a list literal (typed as an Array) -> "comparing Seq[UInt32] with Array[int, 4]" | no |
| zip_works | not portable | `zip` + `collect` into tuples | n/a |
| test_adaptor_requires_without_laws | not portable | user `Iterator` + `IteratorSpecImpl` without laws; `find`/`find_map`/`position` closures | n/a |
