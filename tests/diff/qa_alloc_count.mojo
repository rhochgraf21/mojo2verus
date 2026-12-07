# `alloc[T]({count = n})` (the current std.memory API) is an Allocation, the same region model as
# `alloc(Layout[T](count=n))`. Elements that are not trivially copyable can be allocated and freed. (The
# deprecated `alloc[T](count=n)` returns a bare pointer instead, and is rejected.)

from std.memory import alloc, dealloc


struct Big:
    var a: Int
    var b: String


def main():
    var allocation = alloc[Int]({count = 4})
    var p = allocation.unsafe_ptr()
    p[] = 10
    p[unsafe_offset=3] = 30
    var total = p[] + p[unsafe_offset=3]
    print(total)
    dealloc(allocation^)
    var flags = alloc[Bool]({count = 2})
    var q = flags.unsafe_ptr()
    q[] = True
    print(q[])
    dealloc(flags^)
    var bigs = alloc[Big]({count = 3})
    dealloc(bigs^)
    print("done")
