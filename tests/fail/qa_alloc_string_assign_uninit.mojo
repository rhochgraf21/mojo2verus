# expect-stage: verus
# `p[] = v` on a String slot destroys the value it holds first: on fresh memory that is undefined (Mojo's
# docs: use `unsafe_write`), so the assignment's obligation fails.

from std.memory import alloc, dealloc


def main():
    var allocation = alloc[String]({count = 1})
    var p = allocation.unsafe_ptr()
    p[] = "hi"
    print(p[])
    p.unsafe_deinit_pointee()
    dealloc(allocation^)
