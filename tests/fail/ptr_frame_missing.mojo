# expect-error: assertion failed
# Without unchanged_except, the caller cannot know set_one left slot 1 alone.
from std.memory.alloc import alloc, dealloc, Layout


@requires(valid(p, 1))
@ensures(initialized(p, 1))
def set_one(p: Pointer[mut=True, Int32, _]):
    p[] = 1


def main():
    var a = alloc(Layout[Int32](count=4))
    var p = a.unsafe_ptr()
    p.unsafe_offset(1).unsafe_write(Int32(7))
    set_one(p)
    var x = p[unsafe_offset=1]
    prove(x == 7)
    dealloc(a^)
