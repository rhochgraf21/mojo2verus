# expect-error: aliasing
from std.memory.alloc import alloc, dealloc, Layout


def copy1(dst: Pointer[mut=True, Int32, _], src: Pointer[mut=True, Int32, _]):
    dst[] = src[]


def main():
    var a = alloc(Layout[Int32](count=4))
    var p = a.unsafe_ptr()
    p.unsafe_write(Int32(1))
    copy1(p.unsafe_offset(1), p)
    dealloc(a^)
