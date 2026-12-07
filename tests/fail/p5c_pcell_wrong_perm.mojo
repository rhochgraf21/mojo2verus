# expect-error: precondition not satisfied
# A cell's contents are reached only with that cell's permission (vstd: `perm.id() == cell.id()`).
from m2v import PCell, PointsTo


def main():
    var p1 = PointsTo[UInt32]()
    var c1 = PCell[UInt32](p1)
    var p2 = PointsTo[UInt32]()
    var c2 = PCell[UInt32](p2)
    c1.put(p2, 5)
    print(1)
