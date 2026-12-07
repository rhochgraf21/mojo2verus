# expect-error: precondition not satisfied
# A pointer's memory is reached only with its own permission (vstd: `perm.pptr() == p`).
from m2v import PPtr, PtrPointsTo


def main():
    var p1 = PtrPointsTo[Int]()
    var a = PPtr[Int](p1, 1)
    var p2 = PtrPointsTo[Int]()
    var b = PPtr[Int](p2, 2)
    print(a.read(p2))
