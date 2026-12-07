# verus-test: mut_refs_slices_arrays.rs::slice_basic
# verus-expect: fail 3
# Partial port (Verus: fail 8; the ported subset has 3 FAILS lines). `&mut [u64]` is
# `Span[mut=True, UInt64, _]`; `Box<[u64]>` (an owned slice) is an owned `var x: List[UInt64]`;
# `let x_ref = &mut x[1]; *x_ref = 20` is `ref x_ref = x[1]; x_ref = 20`; `x@ =~= seq![..]` is `x == [..]`.
# Omitted: the functions over tuples of `&mut [(u64, u64)]` (`ref mut` match bindings, shared borrows of
# a field through the tuple) and `Pair { a: 13, .. (*x)[1] }` (Mojo has no struct-update syntax).
@requires(x == [5, 7, 8])
def test_assign_slice_box(var x: List[UInt64]):
    x[1] = 20
    prove(x == [5, 20, 8])


@requires(x == [5, 7, 8])
def fail_assign_slice_box(var x: List[UInt64]):
    x[1] = 20
    prove(x == [5, 20, 8])
    prove(False)  # FAILS


@requires(x == [5, 7, 8])
def test_assign_slice_mut_ref(x: Span[mut=True, UInt64, _]):
    x[1] = 20
    prove(x == [5, 20, 8])


@requires(x == [5, 7, 8])
def fail_assign_slice_mut_ref(x: Span[mut=True, UInt64, _]):
    x[1] = 20
    prove(x == [5, 20, 8])
    prove(False)  # FAILS


@requires(x == [5, 7, 8])
def test_mut_ref_of_slice_index(x: Span[mut=True, UInt64, _]):
    ref x_ref = x[1]
    x_ref = 20
    prove(x == [5, 20, 8])


@requires(x == [5, 7, 8])
def fail_mut_ref_of_slice_index(x: Span[mut=True, UInt64, _]):
    ref x_ref = x[1]
    x_ref = 20
    prove(x == [5, 20, 8])
    prove(False)  # FAILS
