# check-flags: --wrapping
# expect-unverified
# Untracked memory: `ThinAllocation[T]` struct fields, `alloc(...).unsafe_leak()` / `.into_thin()`,
# `Pointer[T, MutUntrackedOrigin]` (in Optionals and linked structures), `ThinAllocation(unsafe_owned_ptr=p)`,
# `dealloc`, Layout values, `var` variadic arguments, and a `ref` result through untracked memory. The translation
# runs these on a run-time heap; none of it verifies (each operation requires `m2v_untracked()`), so this test
# is compared with Mojo only (`tests/fail/qa_untracked_never_verifies.mojo` is the soundness side).
from std.memory import alloc, dealloc, Layout, ThinAllocation


struct Counter:
    comptime _layout = Layout[Int].single()
    var _alloc: ThinAllocation[Int]

    def __init__(out self, value: Int):
        self._alloc = alloc(Self._layout).into_thin()
        self._alloc.unsafe_ptr().unsafe_write(value)

    def increment(mut self):
        self._alloc.unsafe_ptr()[] += 1

    def get(self) -> Int:
        return self._alloc.unsafe_ptr()[]

    def __deinit__(deinit self):
        dealloc(self._alloc^.unsafe_with_layout(Self._layout))


struct Node(Movable):
    comptime NodePointer = Pointer[Self, MutUntrackedOrigin]
    var value: String
    var next: Optional[Self.NodePointer]

    def __init__(out self, value: String):
        self.value = value
        self.next = {}


struct Buf[T: Copyable & Deinitable]:
    var _data: ThinAllocation[Self.T]
    var _size: Int

    def __init__(out self, var *elements: Self.T):
        self._size = len(elements)
        self._data = alloc[Self.T]({count = self._size}).into_thin()
        var ptr = self._data.unsafe_ptr()
        for i in range(self._size):
            ptr.unsafe_offset(i).unsafe_write(elements[i].copy())

    def __getitem__(self, i: Int) raises -> ref[self] Self.T:
        if i < self._size:
            return self._data.unsafe_ptr().unsafe_origin_cast[origin_of(self)]()[unsafe_offset=i]
        raise Error("Out of bounds")

    def __deinit__(deinit self):
        var ptr = self._data.unsafe_ptr()
        for i in range(self._size):
            ptr.unsafe_offset(i).unsafe_deinit_pointee()
        dealloc(self._data^.unsafe_with_layout({count = self._size}))


def print_bytes(bytes: Pointer[mut=False, Byte, _], count: Int):
    for i in range(count):
        print(hex(bytes[unsafe_offset=i]), end=" ")
    print()


def main() raises:
    var text = String("Hey")
    var bytes = text.unsafe_ptr()  # an untracked copy of the bytes (its origin is mutable)
    print(origin_of(bytes).mut, hex(-5), hex(Int8(-1)), hex(UInt8(255)))
    print_bytes(bytes, text.byte_length())  # an instance of print_bytes taking an untracked pointer

    var c = Counter(5)
    c.increment()
    print(c.get())

    var layout = Layout[Node].single()
    var head: Pointer[Node, MutUntrackedOrigin] = alloc(layout).unsafe_leak()
    head.unsafe_write(Node("one"))
    var second = alloc(layout).unsafe_leak()
    second.unsafe_write(Node("two"))
    head[].next = second
    head[].value += "!"
    var cur: Optional[Pointer[Node, MutUntrackedOrigin]] = head
    for _ in range(2):
        var p = cur.value()
        print(p[].value)
        cur = p[].next
    print(Bool(cur))
    for q in [head, second]:
        q.unsafe_deinit_pointee()
        dealloc(ThinAllocation(unsafe_owned_ptr=q).unsafe_with_layout(layout))

    var a = Buf(10, 20, 30)
    print(a[1], a[2])
    var s = Buf(String("x"), String("y"))
    print(s[0] + s[1])
