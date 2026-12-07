# expect-error: precondition not satisfied
# Taking from an empty cell is undefined (Mojo's model aborts); the permission must say it is initialized.
from m2v import PCell, PointsTo


def main():
    var p = PointsTo[UInt32]()
    var c = PCell[UInt32](p)
    print(c.take(p))
