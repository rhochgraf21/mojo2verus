# expect-error: use of uninitialized value
# Freeing gives the permission away (`perm^`): using the memory afterwards has no permission left.
from m2v import PPtr, PtrPointsTo


def main():
    var p = PtrPointsTo[Int]()
    var a = PPtr[Int](p, 1)
    _ = a.take(p)
    a.free(p^)
    print(a.read(p))
