# raw_ptrs.rs

13 cases: 1 ported, 12 not portable; 1/1 ported verdicts match Verus.

| case | status | reason / notes | verdict match |
|---|---|---|---|
| basics | not portable | raw pointer views (`x@.addr`, provenance, metadata), `with_addr`, casts between pointee types; 5 of its 9 expected failures are about those. The `test_manipulating*` / `test_ptr_*_different` / `test_ptr_*_uninit` functions (typed `PointsTo` discipline) would map to m2v `PPtr`/`PtrPointsTo` (Phase 5d), but a raw `*mut u8` parameter with an unrelated token (`assume(x == pt.ptr())`) has no counterpart: a PPtr's permission is only created with it, and the case is one verdict | n/a |
| pointer_cast_to_ints | not portable | pointer-to-integer casts and `x@.addr` | n/a |
| pointer_cast_slice_and_str | not portable | slice/str fat-pointer casts and metadata | n/a |
| pointer_exec_eq_is_not_spec_eq | not portable | exec pointer equality vs spec equality of unrelated pointer params (Mojo pointer params are region offsets; aliasing params rejected) | n/a |
| points_to_move_error | not portable | tracked `PointsTo` moves (Rust ownership error); with m2v `PtrPointsTo` the double `pt^` is a Mojo `mojo build` move error (convention: not portable) | n/a |
| ptr_ref_lifetime_error | not portable | Rust lifetime error on `ptr_ref` borrow of a tracked token; m2v `PPtr.read` returns a copy, so there is no borrow to outlive | n/a |
| compare_const_mut_pointers | not portable | `assume_specification` for `<*const T as PartialOrd>::lt`, pointer-to-usize casts | n/a |
| not_supported_int_to_ptr_cast | not portable | integer-to-pointer cast (Verus limitation error) | n/a |
| raw_borrow_outside_verified_code | not portable | `&raw const` in unverified Rust code | n/a |
| raw_borrow_not_supported_in_verified_code | not portable | `&raw const` (Verus limitation error) | n/a |
| not_supported_deref_ptr | not portable | Rust `unsafe { *x }` deref (Verus limitation error) | n/a |
| allocate_in_bounds | ported | 8-byte block split into two u32 tokens as an allocation of two UInt32 slots | yes (expect ok, got ok) |
| ptr_ref2_lifetime | not portable | `SharedReference<'static>` lifetime errors | n/a |
