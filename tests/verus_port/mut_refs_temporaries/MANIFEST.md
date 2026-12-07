# mut_refs_temporaries.rs

19 cases: 0 ported, 19 not portable.

Every case exercises Verus' new mutable-reference model on temporaries: places built from `&mut` values
returned by functions or stored in tuples/structs, `has_resolved` resolution points, and prophecy
(`mut_ref_future`). Mojo has no first-class mutable references in values (only `mut` arguments and
read-only `ref` aliases), so none of these programs can be written; the few sub-functions that do not need
references (e.g. `(a, b).0 = 5` on a temporary tuple) are a minority inside each case and porting them alone
would change the expected failure count.

| case | status | reason / notes | verdict match |
|---|---|---|---|
| temporary_place_in_assign | not portable | assignments through temporary places built from `&mut` values (functions returning `&mut`/pairs of `&mut`, `*(&mut a, &mut b).0 = v`, block expressions yielding `&mut`), `mut_ref_current`/`mut_ref_future`; Mojo has no first-class mutable references | n/a |
| temporary_place_in_assign_op | not portable | assignments through temporary places built from `&mut` values (functions returning `&mut`/pairs of `&mut`, `*(&mut a, &mut b).0 = v`, block expressions yielding `&mut`), `mut_ref_current`/`mut_ref_future`; Mojo has no first-class mutable references | n/a |
| temporary_place_in_assign_op_with_overflow | not portable | assignments through temporary places built from `&mut` values (functions returning `&mut`/pairs of `&mut`, `*(&mut a, &mut b).0 = v`, block expressions yielding `&mut`), `mut_ref_current`/`mut_ref_future`; Mojo has no first-class mutable references | n/a |
| temporary_place_in_move | not portable | assignments through temporary places built from `&mut` values (functions returning `&mut`/pairs of `&mut`, `*(&mut a, &mut b).0 = v`, block expressions yielding `&mut`), `mut_ref_current`/`mut_ref_future`; Mojo has no first-class mutable references | n/a |
| temporary_place_ctor_update_tail | not portable | struct-update tail producing `&mut` fields, tracked structs, broadcast resolver axioms | n/a |
| temporary_place_in_let_stmt | not portable | `let x = mut_ref_pairs(&mut a, &mut b).0` (a `&mut` in a local), tracked structs | n/a |
| temporary_place_in_let_stmt_with_pattern | not portable | tuple patterns binding `&mut` values from temporaries | n/a |
| temporary_place_let_stmt_with_mut_pat | not portable | match-ergonomics patterns `let (x, y) = mut_ref_pairs(&mut a, &mut b).0` binding `&mut` into tuple places | n/a |
| temporary_place_in_match | not portable | `match` on a temporary tuple of `&mut` values | n/a |
| temporary_place_in_match_with_mut | not portable | same, with `mut` bindings | n/a |
| temporary_place_in_match_with_mut_and_option | not portable | user `Option` enum matched through `&mut` temporaries (binding-mode `ref mut`) | n/a |
| temporary_place_in_match_with_option | not portable | `Option<&mut u64>` temporaries | n/a |
| temporary_place_in_mut_borrow | not portable | `&mut` of a temporary place of `&mut` values | n/a |
| mut_refs_of_mut_refs | not portable | `&mut &mut u64` | n/a |
| temporary_place_in_shared_borrow | not portable | `&` of a temporary `&mut` (`&(&mut a)`) | n/a |
| temporary_place_unused | not portable | unused `&mut` temporaries and `has_resolved` broadcast axioms | n/a |
| resolving_and_side_effects_in_ghost_temporary | not portable | `Ghost<int>` behind a `&mut` local, `borrow_mut`, tracked `has_resolved` | n/a |
| assign_eval_ordering_with_temporary | not portable | `*mut_ref_id(&mut a) = a` (a function returning `&mut`) | n/a |
| temporary_is_never | not portable | never type `!` and `&mut` local with `has_resolved` | n/a |
