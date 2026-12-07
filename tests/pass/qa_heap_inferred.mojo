# A function that dereferences an untracked pointer argument without stating heap facts gets inferred
# preconditions (the block is live, the cells it reads are initialized), which its callers prove.
from std.memory import alloc, dealloc, Layout, ThinAllocation


def show(p: Pointer[Int, MutUntrackedOrigin]) -> Int:
    return p[] + 0


def main():
    var layout = Layout[Int].single()
    var p = alloc(layout).unsafe_leak()
    p.unsafe_write(41)
    print(show(p))
    dealloc(ThinAllocation(unsafe_owned_ptr=p).unsafe_with_layout(layout))
