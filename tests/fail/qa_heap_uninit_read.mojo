# expect-stage: verus
# expect-mojo: 10
# A fresh allocation is uninitialized: reading it is undefined in Mojo.
from std.memory import alloc, dealloc, Layout, ThinAllocation


def main():
    var layout = Layout[Int](count=2)
    var p = alloc(layout).unsafe_leak()
    print(p[])
    dealloc(ThinAllocation(unsafe_owned_ptr=p).unsafe_with_layout(layout))
