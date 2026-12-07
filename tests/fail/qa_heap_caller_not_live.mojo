# expect-stage: verus
# expect-mojo: 16
# The inferred precondition of `show` (its pointer argument is live and initialized) is not met after the free.
from std.memory import alloc, dealloc, Layout, ThinAllocation


def show(p: Pointer[Int, MutUntrackedOrigin]) -> Int:
    return p[] + 0


def main():
    var layout = Layout[Int].single()
    var p = alloc(layout).unsafe_leak()
    p.unsafe_write(41)
    dealloc(ThinAllocation(unsafe_owned_ptr=p).unsafe_with_layout(layout))
    print(show(p))
