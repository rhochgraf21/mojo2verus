# expect-error: precondition not satisfied
# vstd's free requires the memory to be emptied first (take it, or use into_inner).
from m2v import PPtr, PtrPointsTo


def main():
    var p = PtrPointsTo[Int]()
    var a = PPtr[Int](p, 3)
    a.free(p^)
    print(1)
