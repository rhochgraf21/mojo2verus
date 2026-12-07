# verus-test: cell_lib.rs::cell_none_replace
# verus-expect: fail 1
from m2v import PCell, PointsTo


def f():
    var token1 = PointsTo[UInt32]()
    var cell1 = PCell[UInt32](token1)
    var x = cell1.replace(token1, 7)  # FAILS
