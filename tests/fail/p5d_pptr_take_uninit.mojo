# expect-error: precondition not satisfied
# Reading memory that holds no value is undefined: the permission must say it is initialized.
from m2v import PPtr, PtrPointsTo


def main():
    var p = PtrPointsTo[Int]()
    var a = PPtr[Int](p)
    print(a.read(p))
