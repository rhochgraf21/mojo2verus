# expect-error: use of uninitialized value
# expect-stage: mojo
from std.memory.alloc import alloc, dealloc, Layout


def main():
    var a = alloc(Layout[Int32](count=4))
    var p = a.unsafe_ptr()
    p.unsafe_write(Int32(1))
    dealloc(a^)
    print(p[])
