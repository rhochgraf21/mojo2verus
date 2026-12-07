# verus-test: cell_lib.rs::cell_some_put
# verus-expect: fail 1
from m2v import PCell, PointsTo


def f():
    var token1 = PointsTo[UInt32]()
    var cell1 = PCell[UInt32](token1)
    cell1.put(token1, 7)
    cell1.put(token1, 5)  # FAILS
