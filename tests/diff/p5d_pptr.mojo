# m2v.PPtr against `mojo run`: new/empty, read, write, put, take, free, into_inner, nodes linking nodes.
from m2v import PPtr, PtrPointsTo


@fieldwise_init
struct Node(ImplicitlyCopyable, Movable):
    var value: Int
    var next: Optional[PPtr[Node]]


@requires(perm.pptr() == p and perm.is_init())
@ensures(result == perm.value().value)
def get(p: PPtr[Node], perm: PtrPointsTo[Node]) -> Int:
    return p.read(perm).value


def main():
    var p1 = PtrPointsTo[Node]()
    var n1 = PPtr[Node](p1, Node(1, None))
    var p2 = PtrPointsTo[Node]()
    var n2 = PPtr[Node](p2, Node(2, n1))
    var h = n2.read(p2)
    prove(h.value == 2)
    var v = get(h.next.value(), p1)
    prove(v == 1)
    n1.write(p1, Node(5, None))
    prove(p1.value().value == 5)
    var pe = PtrPointsTo[Int]()
    var e = PPtr[Int](pe)
    e.put(pe, 3)
    var x = e.take(pe)
    prove(x == 3 and pe.is_uninit())
    e.free(pe^)
    print(h.value, v, x, n2.into_inner(p2^).value)
