# String elements through a pointer: `unsafe_write` initializes a slot, a read is a copy, `p[] = v` and
# `p[] += v` replace an initialized value, and `unsafe_deinit_pointee()` destroys it (the slot is then
# uninitialized). The proofs follow the values.

from std.memory import alloc, dealloc


def main():
    var allocation = alloc[String]({count = 2})
    var p = allocation.unsafe_ptr()
    p.unsafe_write("Testing")
    p[] += " pointers"
    prove(p[] == "Testing pointers")
    var q = p.unsafe_offset(1)
    var source = String("Hello")
    q.unsafe_write(source.copy())
    var written = q[].copy()
    q[] = "Bye"
    print(p[], written, q[], source)
    prove(written == "Hello" and q[] == "Bye")
    p.unsafe_deinit_pointee()
    p.unsafe_write("again")
    print(p[])
    p.unsafe_deinit_pointee()
    q.unsafe_deinit_pointee()
    dealloc(allocation^)
