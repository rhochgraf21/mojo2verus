# A linked stack of heap nodes (m2v.PPtr, vstd simple_pptr): the permissions live in a ghost TrackedMap and
# the pointers in a ghost List, tied together by the struct invariant; push and pop keep it.
from m2v import PPtr, PtrPointsTo, TrackedMap


@fieldwise_init
struct Node(ImplicitlyCopyable, Movable):
    var value: Int
    var next: Optional[PPtr[Node]]


@ghost
struct StackState(Movable):
    var ptrs: List[PPtr[Node]]                         # node i from the bottom
    var perms: TrackedMap[Int, PtrPointsTo[Node]]      # the permission of node i

    @ensures(len(self.ptrs) == 0)
    def __init__(out self):
        self.ptrs = List[PPtr[Node]]()
        self.perms = TrackedMap[Int, PtrPointsTo[Node]]()


@wf(forall(Int, lambda i: implies(0 <= i and i < len(self.gs.ptrs), trigger(i in self.gs.perms))))
@wf(forall(Int, lambda i: implies(0 <= i and i < len(self.gs.ptrs),
    trigger(self.gs.perms[i]).pptr() == self.gs.ptrs[i] and self.gs.perms[i].is_init()
    and (self.gs.perms[i].value().next is None) == (i == 0)
    and implies(i > 0, self.gs.perms[i].value().next.value() == self.gs.ptrs[i - 1]))))
@wf((self.head is None) == (len(self.gs.ptrs) == 0))
@wf(implies(len(self.gs.ptrs) > 0, self.head.value() == self.gs.ptrs[len(self.gs.ptrs) - 1]))
struct Stack(Movable):
    var head: Optional[PPtr[Node]]
    var gs: StackState

    @ensures(len(self.gs.ptrs) == 0)
    def __init__(out self):
        self.head = None
        self.gs = StackState()

    @ensures(len(self.gs.ptrs) == len(old(self).gs.ptrs) + 1)
    def push(mut self, v: Int):
        var perm = PtrPointsTo[Node]()
        var p = PPtr[Node](perm, Node(v, self.head))
        self.gs.perms.tracked_insert(len(self.gs.ptrs), perm^)
        self.gs.ptrs = ghost(self.gs.ptrs + [p])
        self.head = p

    @requires(len(self.gs.ptrs) > 0)
    @ensures(len(self.gs.ptrs) == len(old(self).gs.ptrs) - 1)
    def pop(mut self) -> Int:
        var p = self.head.value()
        var perm = self.gs.perms.tracked_remove(len(self.gs.ptrs) - 1)
        var node = p.into_inner(perm^)
        self.gs.ptrs = ghost(self.gs.ptrs[: len(self.gs.ptrs) - 1])
        self.head = node.next
        return node.value


def main():
    var s = Stack()
    s.push(1)
    s.push(2)
    s.push(3)
    var a = s.pop()
    var b = s.pop()
    print(a, b)
