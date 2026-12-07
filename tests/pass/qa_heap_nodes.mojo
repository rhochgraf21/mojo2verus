# Untracked memory, verified (ghost heap): two nodes pointing at each other, a function with heap contracts and
# @modifies, and proofs about the values after the calls.
from std.memory import alloc, dealloc, Layout, ThinAllocation


@fieldwise_init
struct Node(Copyable):
    var value: Int
    var next: Pointer[Node, MutUntrackedOrigin]
    var has_next: Bool


@requires(init(p) and p[].value < 1000)
@ensures(init(p) and p[].value == old(p[].value) + 1)
@modifies(p)
def bump(p: Pointer[Node, MutUntrackedOrigin]):
    p[].value += 1


def main():
    var layout = Layout[Node].single()
    var a = alloc(layout).unsafe_leak()
    var b = alloc(layout).unsafe_leak()
    a.unsafe_write(Node(1, b, True))
    b.unsafe_write(Node(2, a, False))
    bump(a)
    bump(a)
    var x = a[].value
    var y = b[].value
    prove(x == 3 and y == 2)
    print(x, y)
    dealloc(ThinAllocation(unsafe_owned_ptr=a).unsafe_with_layout(layout))
    dealloc(ThinAllocation(unsafe_owned_ptr=b).unsafe_with_layout(layout))
