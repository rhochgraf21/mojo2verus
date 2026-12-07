# verus-test: cell_lib.rs::test_ptr_smoke
# verus-expect: fail 1
# raw_ptr -> simple_pptr (vstd builds `PPtr::empty` from exactly this): `allocate(4, 4)` +
# `token.into_typed::<u32>(ptr as usize)` + `ptr as *mut u32` -> `var token = PtrPointsTo[UInt32]()` +
# `var ptr = PPtr[UInt32](token)` (the layout facts `global layout` / `layout_for_type_is_valid` /
# `assume(size_of..)` only enable that allocation and are dropped); `ptr_mut_write` on uninit memory -> `put`,
# on init memory -> `write`; `ptr_mut_read` -> `take`; `ptr_ref` -> `read`; `token.into_raw()` +
# `deallocate(.., Tracked(dealloc))` -> `ptr.free(token^)`; `Tracked(&mut t)` / `Tracked(&t)` -> `t`.
from m2v import PPtr, PtrPointsTo


def test():
    var token = PtrPointsTo[UInt32]()
    var ptr = PPtr[UInt32](token)

    prove(token.pptr() == ptr)
    prove(token.is_uninit())

    ptr.put(token, 5)
    prove(token.pptr() == ptr)
    prove(token.is_init() and token.value() == 5)

    var t = ptr.read(token)
    prove(t == 5)

    var x = ptr.take(token)
    prove(token.pptr() == ptr)
    prove(token.is_uninit())
    prove(x == 5)

    ptr.free(token^)
    prove(False)  # FAILS
