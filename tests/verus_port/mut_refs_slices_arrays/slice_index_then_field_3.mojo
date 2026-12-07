# verus-test: mut_refs_slices_arrays.rs::slice_index_then_field_3
# verus-expect: reject
# `s: &mut [(u64, u64)]` -> `mut s: List[Tuple[UInt64, UInt64]]` (mojo2verus has no `Span`; the body never
# resizes); `&mut s[0].0` -> the `mut` argument `s[0][0]`; tuple literals in specs typed `(UInt64(0), UInt64(1))`.
def upd(mut a: UInt64, mut b: UInt64):
    pass


@requires(len(s) > 2 and s[0] == (UInt64(0), UInt64(1)) and s[1] == (UInt64(2), UInt64(3)))
def test_same_idx_same_fields(mut s: List[Tuple[UInt64, UInt64]]):
    upd(s[0][0], s[0][0])
