# expect-error: precondition not satisfied
# Reading memory that was never written is undefined in Mojo (observed: garbage).
from std.memory.alloc import alloc, dealloc, Layout


def main():
    var a = alloc(Layout[Int32](count=4))
    var p = a.unsafe_ptr()
    p.unsafe_offset(0).unsafe_write(Int32(1))
    print(p[unsafe_offset=1])
    dealloc(a^)
