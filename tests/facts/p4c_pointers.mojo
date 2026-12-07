from std.memory.alloc import alloc, dealloc, Layout

def main():
    var a = alloc(Layout[Int32](count=8))
    var p = a.unsafe_ptr()
    for i in range(8):
        p.unsafe_offset(i).unsafe_write(Int32(i * 10))
    print(p[unsafe_offset=2], p.unsafe_offset(3)[])
    p[unsafe_offset=1] = 5
    p.unsafe_offset(6)[] = 66
    print(p[unsafe_offset=1], p[unsafe_offset=6])
    var v = p.unsafe_load[width=4]()
    print(v)
    p.unsafe_offset(4).unsafe_store(v * 2)
    print(p[unsafe_offset=4], p[unsafe_offset=7], len(a), a.layout().count())
    var q = p + 2
    print(q[], q - p)
    dealloc(a^)
