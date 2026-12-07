# OwnedPointer[T] is unique ownership (never copied or aliased, and Mojo 1.2 cannot build recursive ones),
# so it is represented by the value it owns: `OwnedPointer(v)` is v, and `p[]` reads and writes it.
from std.memory import OwnedPointer


struct Holder(Movable):
    var p: OwnedPointer[String]

    def __init__(out self, s: String):
        self.p = OwnedPointer(s)


def main():
    var ptr: OwnedPointer[Int]
    ptr = OwnedPointer(100)
    ptr[] += 10
    print(ptr[])
    var h = Holder("abc")
    h.p[] += "d"
    print(h.p[])
    var q = OwnedPointer[Int](5)
    q[] = q[] * 2
    print(q[])
