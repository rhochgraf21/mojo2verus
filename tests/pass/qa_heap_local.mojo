# Untracked memory used within one function verifies (ghost heap): the allocation is live and initialized where it
# is read, and freed once. (Before the ghost heap, no program using untracked memory could verify.)
from std.memory import alloc, dealloc, Layout, ThinAllocation


def main():
    var layout = Layout[Int].single()
    var p = alloc(layout).unsafe_leak()
    p.unsafe_write(42)
    print(p[])
    dealloc(ThinAllocation(unsafe_owned_ptr=p).unsafe_with_layout(layout))
