# expect-stage: verus
# expect-mojo: 12
# Freeing an allocation twice is undefined in Mojo: the second free's precondition (a live block) fails.
from std.memory import alloc, dealloc, Layout, ThinAllocation


def main():
    var layout = Layout[Int].single()
    var p = alloc(layout).unsafe_leak()
    p.unsafe_write(1)
    dealloc(ThinAllocation(unsafe_owned_ptr=p).unsafe_with_layout(layout))
    dealloc(ThinAllocation(unsafe_owned_ptr=p).unsafe_with_layout(layout))
