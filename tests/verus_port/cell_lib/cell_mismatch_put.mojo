# verus-test: cell_lib.rs::cell_mismatch_put
# verus-expect: fail 1
# Each `PCell::<u32>::empty()` -> a fresh `PointsTo` + `PCell(perm)`.
from m2v import PCell, PointsTo


def f():
    var token1 = PointsTo[UInt32]()
    var cell1 = PCell[UInt32](token1)
    var token2 = PointsTo[UInt32]()
    var cell2 = PCell[UInt32](token2)
    cell1.put(token2, 5)  # FAILS
