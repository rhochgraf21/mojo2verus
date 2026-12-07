# expect-stage: verus
# expect-mojo: 10
# Writing one cell past the end of an allocation.
from std.memory import alloc, dealloc, Layout, ThinAllocation


def main():
    var layout = Layout[Int](count=2)
    var p = alloc(layout).unsafe_leak()
    p.unsafe_offset(2).unsafe_write(7)
    dealloc(ThinAllocation(unsafe_owned_ptr=p).unsafe_with_layout(layout))
