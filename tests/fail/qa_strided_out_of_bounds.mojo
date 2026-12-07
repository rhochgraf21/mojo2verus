# expect-stage: verus
# A strided load reads slot `off + k * stride` for every lane: with 8 lanes at stride 3 from 0 the last lane is
# slot 21, outside a 20-element allocation, so the load's precondition fails (Mojo reads out of bounds).
from std.memory.alloc import alloc, dealloc, Layout


def main():
    var a = alloc(Layout[UInt8](count=20))
    var p = a.unsafe_ptr()
    for i in range(20):
        invariant(valid(p, 20))
        invariant(initialized(p, i))
        p.unsafe_offset(i).unsafe_write(UInt8(i))
    print(p.unsafe_strided_load[width=8](3))
    dealloc(a^)
