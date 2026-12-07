# verus-test: examples/doubly_linked.rs
# verus-expect: ok
# Partial port (vstd::simple_pptr PPtr/PointsTo -> m2v PPtr/PtrPointsTo, tracked Map -> TrackedMap).
# - `DoublyLinkedList<V>` is instantiated at V = u32 (the type `main::run` uses): m2v PPtr contents
#   are ImplicitlyCopyable structs with trivial fields, so `Node` is not generic.
# - `Tracked<GhostState<V>>` -> a `@ghost struct GhostState` field; `nat` keys -> `Int` (spec int) keys.
# - `prev_of(i)` / `next_of(i)` (spec fns returning Option) -> `is_prev_of(i, p)` / `is_next_of(i, p)`
#   (`p == prev_of(i)`): a @spec fn returning `None` is rejected ("`None` needs an Optional context").
# - `view()` (`Seq::new(len, |i| map[i].value().payload)`) -> `view_at(i)` with length `len(ptrs)`: a
#   list comprehension in a @spec is rejected ("comprehension in a spec"), and `map(xs, f)` has no index.
#   Seq equalities (`self@ == old(self)@.push(v)`, `.drop_last()`, `=~=`) are stated element-wise
#   (length + `forall i` + last element), which is what `=~=` unfolds to.
# - `assert_by_contradiction!(P, { assert(Q) })` -> `prove(implies(not P, Q))` then `prove(P)`.
# - `assert forall|i| P(i) by { assert(Q(i)) }` -> `prove(forall(.. implies(.., Q(i))))` then
#   `prove(forall(.. P(i)))`.
# The file-level `exec_allows_no_decreases_clause` is @partial on `get` (its loop has no decreases).
# `get(i: usize)` takes `i: Int` (requires 0 <= i): the TrackedMap keys are Int and `Int(j: UInt)` wraps.
# Omitted: push_front / pop_front (`tracked_map_keys_in_place`, no TrackedMap counterpart), get_mut
# (returns `&mut V` into a node), `Iterator<'a, V>` (a struct holding a `&'a` reference). `main::run` is
# adapted to the ported functions: `push_front(1)` -> `push_back(1)` (list 2, 3, 1), the iterator's `value()`
# steps -> `get(0)` / `get(1)`, and the three pops are `pop_back`.
from m2v import PPtr, PtrPointsTo, TrackedMap


# Single node in the list
@fieldwise_init
struct Node(ImplicitlyCopyable, Movable):
    var prev: Optional[PPtr[Node]]
    var next: Optional[PPtr[Node]]
    var payload: UInt32


@ghost
struct GhostState(Movable):
    var ptrs: List[PPtr[Node]]
    var points_to_map: TrackedMap[Int, PtrPointsTo[Node]]

    @ensures(len(self.ptrs) == 0)
    def __init__(out self):
        self.ptrs = List[PPtr[Node]]()
        self.points_to_map = TrackedMap[Int, PtrPointsTo[Node]]()


# Doubly-linked list: head pointer, tail pointer, and in ghost code all the pointers and all the
# PointsTo permissions to access the nodes
struct DoublyLinkedList(Movable):
    var head: Optional[PPtr[Node]]
    var tail: Optional[PPtr[Node]]
    var ghost_state: GhostState

    # `p == prev_of(i)`: p is the pointer to the node of index (i-1), or None if i is 0.
    @spec
    def is_prev_of(self, i: int, p: Optional[PPtr[Node]]) -> Bool:
        if i == 0:
            return p is None
        return p is not None and p.value() == self.ghost_state.ptrs[i - 1]

    # `p == next_of(i)`: p is the pointer to the node of index (i+1), or None if i is the last index.
    @spec
    def is_next_of(self, i: int, p: Optional[PPtr[Node]]) -> Bool:
        if i + 1 == len(self.ghost_state.ptrs):
            return p is None
        return p is not None and p.value() == self.ghost_state.ptrs[i + 1]

    # Node at index `i` is well-formed
    @spec
    def well_formed_node(self, i: int) -> Bool:
        return (i in self.ghost_state.points_to_map
            and self.ghost_state.points_to_map[i].pptr() == self.ghost_state.ptrs[i]
            and self.ghost_state.points_to_map[i].is_init()
            and self.is_prev_of(i, self.ghost_state.points_to_map[i].value().prev)
            and self.is_next_of(i, self.ghost_state.points_to_map[i].value().next))

    # Linked list is well-formed
    @spec
    def well_formed(self) -> Bool:
        if len(self.ghost_state.ptrs) == 0:
            return (forall(Int, lambda i: implies(0 <= i and i < len(self.ghost_state.ptrs),
                        trigger(self.well_formed_node(i))))
                and self.head is None and self.tail is None)
        return (forall(Int, lambda i: implies(0 <= i and i < len(self.ghost_state.ptrs),
                    trigger(self.well_formed_node(i))))
            and self.head is not None and self.head.value() == self.ghost_state.ptrs[0]
            and self.tail is not None
            and self.tail.value() == self.ghost_state.ptrs[len(self.ghost_state.ptrs) - 1])

    # Representation of this list as a sequence
    # (`self@` is `Seq::new(ptrs.len(), |i| map[i].value().payload)`: `self@.len()` is
    # `len(self.ghost_state.ptrs)` and `self@[i]` is `self.view_at(i)`)
    @spec
    def view_at(self, i: int) -> UInt32:
        return self.ghost_state.points_to_map[i].value().payload

    # Construct a new, empty, doubly-linked list.
    @ensures(self.well_formed())
    @ensures(len(self.ghost_state.ptrs) == 0)
    def __init__(out self):
        self.ghost_state = GhostState()
        self.head = None
        self.tail = None

    # Insert one node, assuming the linked list is empty.
    @requires(self.well_formed())
    @requires(len(self.ghost_state.ptrs) == 0)
    @ensures(self.well_formed())
    @ensures(len(self.ghost_state.ptrs) == len(old(self).ghost_state.ptrs) + 1)
    @ensures(forall(Int, lambda i: implies(0 <= i and i < len(old(self).ghost_state.ptrs),
        trigger(self.view_at(i)) == old(self).view_at(i))))
    @ensures(self.view_at(len(old(self).ghost_state.ptrs)) == v)
    def push_empty_case(mut self, v: UInt32):
        # Allocate a node to contain the payload
        var points_to = PtrPointsTo[Node]()
        var ptr = PPtr[Node](points_to, Node(None, None, v))

        # Update head and tail pointers
        self.tail = ptr
        self.head = ptr

        # Update proof state
        self.ghost_state.ptrs = ghost(self.ghost_state.ptrs + [ptr])
        self.ghost_state.points_to_map.tracked_insert(len(self.ghost_state.ptrs) - 1, points_to^)

    # Insert a value to the end of the list
    @requires(self.well_formed())
    @ensures(self.well_formed())
    @ensures(len(self.ghost_state.ptrs) == len(old(self).ghost_state.ptrs) + 1)
    @ensures(forall(Int, lambda i: implies(0 <= i and i < len(old(self).ghost_state.ptrs),
        trigger(self.view_at(i)) == old(self).view_at(i))))
    @ensures(self.view_at(len(old(self).ghost_state.ptrs)) == v)
    def push_back(mut self, v: UInt32):
        match self.tail:
            case .Some(old_tail_ptr):
                prove(self.well_formed_node(len(self.ghost_state.ptrs) - 1))  # trigger

                # Allocate a new node to go on the end. Its 'prev' field points to the old tail pointer.
                var new_tail_pointsto = PtrPointsTo[Node]()
                var new_tail_ptr = PPtr[Node](new_tail_pointsto, Node(old_tail_ptr, None, v))

                # Update the 'next' pointer of the previous tail node
                # This is all equivalent to `(*old_tail_ptr).next = new_tail_ptr;`
                var old_tail_node = old_tail_ptr.read(
                    self.ghost_state.points_to_map.tracked_borrow(len(self.ghost_state.ptrs) - 1))
                old_tail_node.next = new_tail_ptr
                old_tail_ptr.write(
                    self.ghost_state.points_to_map.tracked_borrow_mut(len(self.ghost_state.ptrs) - 1),
                    old_tail_node)

                # Update `self.tail`
                self.tail = new_tail_ptr

                # Put the new tail's PointsTo into the map
                self.ghost_state.points_to_map.tracked_insert(len(self.ghost_state.ptrs), new_tail_pointsto^)
                self.ghost_state.ptrs = ghost(self.ghost_state.ptrs + [new_tail_ptr])

                # Additional proof work to help the solver show that `self.well_formed()` has been restored.
                prove(self.well_formed_node(len(self.ghost_state.ptrs) - 2))
                prove(self.well_formed_node(len(self.ghost_state.ptrs) - 1))
                prove(forall(Int, lambda i: implies(
                    0 <= i and i < len(self.ghost_state.ptrs) and old(self).well_formed_node(i),
                    trigger(self.well_formed_node(i)))))
                prove(forall(Int, lambda i: implies(0 <= i and i < len(self.ghost_state.ptrs) - 1,
                    trigger(old(self).well_formed_node(i)))))
                prove(forall(Int, lambda i: implies(0 <= i and i < len(self.ghost_state.ptrs) - 1,
                    trigger(old(self).view_at(i)) == self.view_at(i))))
                prove(self.view_at(len(old(self).ghost_state.ptrs)) == v)

                prove(self.well_formed())
            case _:
                # Special case: list is empty
                # Show that the `self.tail == None` implies the list is empty
                prove(implies(not (len(self.ghost_state.ptrs) == 0),
                    self.well_formed_node(len(self.ghost_state.ptrs) - 1)))  # trigger
                prove(len(self.ghost_state.ptrs) == 0)
                self.push_empty_case(v)

    # Take a value from the end of the list. Requires the list to be non-empty.
    @requires(self.well_formed())
    @requires(len(self.ghost_state.ptrs) > 0)
    @ensures(self.well_formed())
    @ensures(len(self.ghost_state.ptrs) == len(old(self).ghost_state.ptrs) - 1)
    @ensures(forall(Int, lambda i: implies(0 <= i and i < len(self.ghost_state.ptrs),
        trigger(self.view_at(i)) == old(self).view_at(i))))
    @ensures(result == old(self).view_at(len(old(self).ghost_state.ptrs) - 1))
    def pop_back(mut self) -> UInt32:
        prove(self.well_formed_node(len(self.ghost_state.ptrs) - 1))

        # Deallocate the last node in the list and get the payload.
        # Note self.tail.value() always succeeds because of the precondition `len > 0`
        var last_ptr = self.tail.value()
        var last_pointsto = self.ghost_state.points_to_map.tracked_remove(len(self.ghost_state.ptrs) - 1)
        var last_node = last_ptr.into_inner(last_pointsto^)
        var v = last_node.payload

        match last_node.prev:
            case .Some(penultimate_ptr):
                prove(len(old(self).ghost_state.ptrs) >= 2)
                prove(old(self).well_formed_node(len(self.ghost_state.ptrs) - 2))

                # Otherwise, we need to set the 'tail' pointer to the (new) tail pointer,
                # i.e., the pointer that was previously the second-to-last pointer.
                self.tail = penultimate_ptr

                # And we need to set the 'next' pointer of the new tail node to None.
                var penultimate_node = penultimate_ptr.read(
                    self.ghost_state.points_to_map.tracked_borrow(len(self.ghost_state.ptrs) - 2))
                penultimate_node.next = None
                penultimate_ptr.write(
                    self.ghost_state.points_to_map.tracked_borrow_mut(len(self.ghost_state.ptrs) - 2),
                    penultimate_node)
            case _:
                # If this was the *only* node in the list, we set both `head` and `tail` to None
                self.tail = None
                self.head = None
                prove(implies(not (len(self.ghost_state.ptrs) == 1),
                    old(self).well_formed_node(len(self.ghost_state.ptrs) - 2)))  # trigger
                prove(len(self.ghost_state.ptrs) == 1)

        # Additional proof work to help the solver show that `self.well_formed()` has been restored.
        self.ghost_state.ptrs = ghost(self.ghost_state.ptrs[: len(self.ghost_state.ptrs) - 1])
        prove(implies(len(self.ghost_state.ptrs) > 0,  # `if len > 0 { assert(..) }` in the proof block
            self.well_formed_node(len(self.ghost_state.ptrs) - 1)))
        prove(forall(Int, lambda i: implies(
            0 <= i and i < len(self.ghost_state.ptrs) and old(self).well_formed_node(i),
            trigger(self.well_formed_node(i)))))
        prove(forall(Int, lambda i: implies(0 <= i and i < len(self.ghost_state.ptrs),
            trigger(old(self).well_formed_node(i)))))
        prove(forall(Int, lambda i: implies(0 <= i and i < len(self.ghost_state.ptrs),
            trigger(self.view_at(i)) == old(self).view_at(i))))

        prove(self.well_formed())

        return v

    # Get the i^th value in the list (Verus returns `&V`; a UInt32 payload is returned by value)
    @partial
    @requires(self.well_formed())
    @requires(0 <= i and i < len(self.ghost_state.ptrs))
    @ensures(result == self.view_at(i))
    def get(self, i: Int) -> UInt32:
        # Iterate the nodes from 0 to j, starting at the head node
        var j = 0
        var ptr = self.head.value()
        while j < i:
            invariant(self.well_formed())
            invariant(0 <= j and j <= i and i < len(self.ghost_state.ptrs))
            invariant(ptr == self.ghost_state.ptrs[j])
            prove(self.well_formed_node(j))  # trigger

            # Get the next node from the 'next' field
            var node_ref = ptr.read(self.ghost_state.points_to_map.tracked_borrow(j))
            var next_ptr = node_ref.next.value()

            j += 1
            ptr = next_ptr

        prove(self.well_formed_node(j))  # trigger

        # Get this node's payload and return it
        var node_ref = ptr.read(self.ghost_state.points_to_map.tracked_borrow(j))
        return node_ref.payload


def run():
    var t = DoublyLinkedList()
    t.push_back(2)
    t.push_back(3)
    t.push_back(1)  # 2, 3, 1
    var v1 = t.get(0)
    prove(v1 == 2)
    var v2 = t.get(1)
    prove(v2 == 3)
    var x = t.pop_back()  # 1
    var y = t.pop_back()  # 3
    var z = t.pop_back()  # 2
    prove(x == 1)
    prove(y == 3)
    prove(z == 2)


def main():
    run()
