from std.memory.alloc import alloc, dealloc, Layout
def fill(p: Pointer[mut=True, Int32, _], n: Int):
    for i in range(n):
        p.unsafe_offset(i).unsafe_write(Int32(i))
def main():
    var a = alloc(Layout[Int32](count=5))
    var p = a.unsafe_ptr()
    fill(p, 5)
    var u = p[unsafe_offset=4]
    print(u, p.unsafe_offset(4) == p + 4)
    dealloc(a^)
    var b = alloc(Layout[Int32](count=2))
    print(b.unsafe_ptr()[unsafe_offset=1])
    dealloc(b^)
