# verus-test: raw_ptrs.rs::allocate_in_bounds
# verus-expect: ok
# Verus allocates 8 bytes (align 4), splits the token into two u32 slots and writes 9 and 14.
# Mojo: an allocation of two UInt32 slots; the region model plays the role of the points-to tokens.
from std.memory.alloc import alloc, dealloc, Layout


def f():
    var block = alloc(Layout[UInt32](count=2))
    var b1_ptr = block.unsafe_ptr()
    var b2_ptr = b1_ptr.unsafe_offset(1)
    b1_ptr.unsafe_write(UInt32(9))
    b2_ptr.unsafe_write(UInt32(14))
    dealloc(block^)
