# cell_lib.rs

25 cases: 19 ported (19/19 verdicts match Verus), 6 not portable.

PCell ports use `from m2v import PCell, PointsTo` (src/mojo2verus/mojo_lib/m2v). Each test body sits in `def test()` / `def f()` as in Verus.

the `ptr_*` cases test the typed `PointsTo<u32>` permission discipline (pointer match, init state) of
raw pointers; the raw allocation plumbing (`allocate` + `into_typed` + `as *mut u32`, layout facts) is exactly
how vstd builds `simple_pptr::PPtr::empty`, so they are ported with `from m2v import PPtr, PtrPointsTo`:
`ptr_mut_write` -> `put` (uninit) / `write` (init), `ptr_mut_read` -> `take`, `ptr_ref` -> `read`,
`into_raw` + `deallocate` -> `free(token^)`. Cases whose point is the raw `Dealloc`/`PointsToRaw` tokens or a
Rust borrow/move error stay not portable.

| case | status | reason / notes | verdict match |
|---|---|---|---|
| test_cell_pass | ported | `PCell::<u32>::empty()` -> `PointsTo[UInt32]()` + `PCell[UInt32](perm)`; `Tracked(&mut t)`/`Tracked(&t)` -> `t`; `view().pcell` -> `id()`; `MemContents::Init(v)` -> `is_init() and value() == v`; shadowing `let x` -> reassignment | yes (expect ok, got ok) |
| test_cell_smoke | ported | test_cell_pass + final `prove(False)  # FAILS` | yes (expect fail 1, got fail 1) |
| test_ptr_pass | ported | `allocate`+`into_typed` -> `PtrPointsTo[UInt32]()` + `PPtr[UInt32](token)`; `token.ptr()` -> `pptr()`, `opt_value()` Init/Uninit -> `is_init() and value() == v` / `is_uninit()`; `ptr_mut_write`->`put`, `ptr_ref`->`read`, `ptr_mut_read`->`take`, `into_raw`+`deallocate`->`free`; the `assume(size_of/align_of)` + `layout_for_type_is_valid` setup dropped | yes (expect ok, got ok) |
| test_ptr_smoke | ported | `allocate`+`into_typed` -> `PtrPointsTo[UInt32]()` + `PPtr[UInt32](token)`; test_ptr_pass + final `prove(False)  # FAILS` | yes (expect fail 1, got fail 1) |
| cell_mismatch_put | ported | two cells; put with the other cell's permission | yes (expect fail 1, got fail 1) |
| cell_mismatch_take | ported |  | yes (expect fail 1, got fail 1) |
| cell_mismatch_replace | ported |  | yes (expect fail 1, got fail 1) |
| cell_mismatch_borrow | ported |  | yes (expect fail 1, got fail 1) |
| cell_some_put | ported | put into an initialized cell | yes (expect fail 1, got fail 1) |
| cell_none_take | ported | take from an uninitialized cell | yes (expect fail 1, got fail 1) |
| cell_none_replace | ported |  | yes (expect fail 1, got fail 1) |
| cell_none_borrow | ported |  | yes (expect fail 1, got fail 1) |
| ptr_mismatch_put | ported | `allocate`+`into_typed` -> `PtrPointsTo[UInt32]()` + `PPtr[UInt32](token)`; `ptr_mut_write(ptr1, token2)` on uninit memory -> `ptr1.put(token2, 5)` | yes (expect fail 1, got fail 1) |
| ptr_mismatch_take | ported | `allocate`+`into_typed` -> `PtrPointsTo[UInt32]()` + `PPtr[UInt32](token)`; `ptr_mut_read(ptr1, token2)` -> `ptr1.take(token2)` | yes (expect fail 1, got fail 1) |
| ptr_mismatch_borrow | ported | `allocate`+`into_typed` -> `PtrPointsTo[UInt32]()` + `PPtr[UInt32](token)`; `ptr_ref(ptr1, token2)` -> `ptr1.read(token2)` | yes (expect fail 1, got fail 1) |
| ptr_mismatch_dispose | ported | raw tokens (no `into_typed`) -> typed `PtrPointsTo[UInt32]`; `deallocate(ptr1, .., token2, dealloc1)` -> `ptr1.free(token2^)` | yes (expect fail 1, got fail 1) |
| ptr_mismatch_dispose2 | not portable | the mismatch is in the `Dealloc` token (`dealloc2` for `ptr1`); m2v PPtr has no separate dealloc token (the permission alone frees) | n/a |
| ptr_some_put | ported | `allocate`+`into_typed` -> `PtrPointsTo[UInt32]()` + `PPtr[UInt32](token)`; first `ptr_mut_write` (uninit) -> `put`, second (init) -> `write` | yes (expect ok, got ok) |
| ptr_write_with_read_perm | not portable | the error (`&` where `&mut` expected) is a Rust type error; a Mojo `var` token passed to a `mut` parameter is fine | n/a |
| ptr_write_after_dealloc | not portable | use after move of the token: a Rust (and Mojo `mojo build`) move error | n/a |
| ptr_none_take | ported | `allocate`+`into_typed` -> `PtrPointsTo[UInt32]()` + `PPtr[UInt32](token)`; `ptr_mut_read` of uninit memory -> `take` | yes (expect fail 1, got fail 1) |
| ptr_none_borrow | ported | `allocate`+`into_typed` -> `PtrPointsTo[UInt32]()` + `PPtr[UInt32](token)`; `ptr_ref` of uninit memory -> `read` | yes (expect fail 1, got fail 1) |
| permission_inherits_sync | not portable | `impl !Sync` / `T: Sync` bounds (Rust auto traits) | n/a |
| permission_inherits_send | not portable | `impl !Send` / `T: Send` bounds (Rust auto traits) | n/a |
| cell_borrow_mut | not portable | `PCell::new(v)` and `borrow_mut` (a `&mut` into the cell) are not in `m2v.PCell` (only empty/put/take/replace/borrow/into_inner) | n/a |
