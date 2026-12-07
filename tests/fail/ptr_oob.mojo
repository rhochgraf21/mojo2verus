# expect-error: assertion failed
from std.memory.alloc import alloc, dealloc, Layout


def main():
    var a = alloc(Layout[Int32](count=4))
    var p = a.unsafe_ptr()
    var q = p.unsafe_offset(5)
    dealloc(a^)
