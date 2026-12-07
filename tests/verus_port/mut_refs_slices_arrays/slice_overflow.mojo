# verus-test: mut_refs_slices_arrays.rs::slice_overflow
# verus-expect: fail 3
# Partial port (Verus: fail 7; the ported subset has 3 FAILS lines). `&mut [u64]` is
# `Span[mut=True, UInt64, _]`; `Box<[u64]>` (an owned slice) is an owned `var x: List[UInt64]`;
# `let x_ref = &mut x[3]` is `ref x_ref = x[3]`. Omitted: the functions over tuples of
# `&mut [(u64, u64)]` (`ref mut` match bindings, borrows through the tuple) and the struct-update
# `Triple { a: 13, .. (*x)[3] }` (no Mojo counterpart).
@requires(x == [5, 7, 8])
def overflow_assign_slice_box(var x: List[UInt64]):
    x[100] = 20  # FAILS


@requires(x == [5, 7, 8])
def overflow_assign_slice_mut_ref(x: Span[mut=True, UInt64, _]):
    x[3] = 20  # FAILS


@requires(x == [5, 7, 8])
def overflow_mut_ref_of_slice_index(x: Span[mut=True, UInt64, _]):
    ref x_ref = x[3]  # FAILS
