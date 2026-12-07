# expect-stage: verus
# expect-mojo: 12
# Reading through a pointer after its allocation is freed: undefined in Mojo, an unprovable obligation here.
from std.memory import alloc, dealloc, Layout, ThinAllocation


def main():
    var layout = Layout[Int].single()
    var p = alloc(layout).unsafe_leak()
    p.unsafe_write(1)
    dealloc(ThinAllocation(unsafe_owned_ptr=p).unsafe_with_layout(layout))
    print(p[])
