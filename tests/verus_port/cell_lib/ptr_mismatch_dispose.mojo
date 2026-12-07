# verus-test: cell_lib.rs::ptr_mismatch_dispose
# verus-expect: fail 1
# raw_ptr -> simple_pptr (vstd builds `PPtr::empty` from exactly this): `allocate(4, 4)` +
# `token.into_typed::<u32>(ptr as usize)` + `ptr as *mut u32` -> `var token = PtrPointsTo[UInt32]()` +
# `var ptr = PPtr[UInt32](token)` (the layout facts `global layout` / `layout_for_type_is_valid` /
# `assume(size_of..)` only enable that allocation and are dropped); `ptr_mut_write` on uninit memory -> `put`,
# on init memory -> `write`; `ptr_mut_read` -> `take`; `ptr_ref` -> `read`; `token.into_raw()` +
# `deallocate(.., Tracked(dealloc))` -> `ptr.free(token^)`; `Tracked(&mut t)` / `Tracked(&t)` -> `t`.
# Here the tokens stay raw (`PointsToRaw`, no `into_typed`); the typed permission plays their role:
# `deallocate(ptr1, 4, 4, Tracked(token2), Tracked(dealloc1))` -> `ptr1.free(token2^)`.
from m2v import PPtr, PtrPointsTo


def f():
    var token1 = PtrPointsTo[UInt32]()
    var ptr1 = PPtr[UInt32](token1)
    var token2 = PtrPointsTo[UInt32]()
    var ptr2 = PPtr[UInt32](token2)
    ptr1.free(token2^)  # FAILS
