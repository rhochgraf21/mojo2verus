# expect-error: not attached to a cell
# A fresh PointsTo is a permission only once a cell is created from it.
from m2v import PCell, PointsTo


def main():
    var p = PointsTo[UInt32]()
    var q = PointsTo[UInt32]()
    var c = PCell[UInt32](p)
    c.put(q, 1)
    print(1)
