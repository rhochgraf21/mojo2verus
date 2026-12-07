# expect-stage: verus
# expect-mojo: 8
# @modifies(p) promises that only p's block changes: writing through q breaks it.
from std.memory import alloc, dealloc, Layout, ThinAllocation


@modifies(p)
def poke(p: Pointer[Int, MutUntrackedOrigin], q: Pointer[Int, MutUntrackedOrigin]):
    q.unsafe_write(1)
    p.unsafe_write(2)


def main():
    var layout = Layout[Int].single()
    var a = alloc(layout).unsafe_leak()
    var b = alloc(layout).unsafe_leak()
    poke(a, b)
    dealloc(ThinAllocation(unsafe_owned_ptr=a).unsafe_with_layout(layout))
    dealloc(ThinAllocation(unsafe_owned_ptr=b).unsafe_with_layout(layout))
