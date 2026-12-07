# verus-test: cell_lib.rs::cell_mismatch_replace
# verus-expect: fail 1
from m2v import PCell, PointsTo


def f():
    var token1 = PointsTo[UInt32]()
    var cell1 = PCell[UInt32](token1)
    var token2 = PointsTo[UInt32]()
    var cell2 = PCell[UInt32](token2)
    cell1.put(token1, 5)
    cell2.put(token2, 5)
    var x = cell1.replace(token2, 7)  # FAILS
