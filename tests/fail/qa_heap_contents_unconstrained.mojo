# expect-stage: verus
# expect-mojo: 21
# Without @modifies or postconditions about contents, a function that writes untracked memory may change any block:
# the caller cannot prove that another block kept its value (here it does, but nothing says so).
from std.memory import alloc, dealloc, Layout, ThinAllocation


def set_one(p: Pointer[Int, MutUntrackedOrigin]):
    p.unsafe_write(1)


def main():
    var layout = Layout[Int].single()
    var a = alloc(layout).unsafe_leak()
    var b = alloc(layout).unsafe_leak()
    b.unsafe_write(5)
    set_one(a)
    var v = b[]
    print(v)
    # wrong without a frame: nothing says b is unchanged
    prove(v == 5)
    dealloc(ThinAllocation(unsafe_owned_ptr=a).unsafe_with_layout(layout))
    dealloc(ThinAllocation(unsafe_owned_ptr=b).unsafe_with_layout(layout))
