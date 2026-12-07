# Observed on Mojo 1.2.0: this does not compile ("field 'next' has non-'Deinitable' type
# 'Optional[OwnedPointer[Node]]'"), also with `Self`, `Deinitable` or `Copyable`; non-recursive OwnedPointer
# fields and `p[]` reads/writes work. Recursive structures need raw pointers (m2v.PPtr).
from std.memory import OwnedPointer


struct Node(Movable):
    var value: Int
    var next: Optional[OwnedPointer[Node]]

    def __init__(out self, value: Int, var next: Optional[OwnedPointer[Node]]):
        self.value = value
        self.next = next^


def length(n: Node) -> Int:
    var k = 1
    if n.next:
        k += length(n.next.value()[])
    return k


def main():
    var p = OwnedPointer(5)
    print(p[])
    p[] = 7
    print(p[])
    var q = p^
    print(q[])
    var a = Node(1, None)
    var b = Node(2, OwnedPointer(a^))
    var c = Node(3, OwnedPointer(b^))
    print(length(c))
    print(c.next.value()[].value)
    c.next.value()[].value = 20
    print(c.next.value()[].value)
    var inner = c.next.take()
    print(inner[].value, c.next.__bool__())
