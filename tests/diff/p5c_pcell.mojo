# vstd-style permissioned cells (m2v.PCell / m2v.PointsTo): every access presents the permission, which
# records the contents; checked against `mojo run`.
from m2v import PCell, PointsTo


@requires(perm.id() == cell.id() and perm.is_init())
@ensures(perm.id() == cell.id() and perm.is_init() and perm.value() == old(perm).value() + 1)
@requires(perm.value() < 100)
def incr(mut cell: PCell[UInt32], mut perm: PointsTo[UInt32]):
    var v = cell.take(perm)
    cell.put(perm, v + 1)


def main():
    var perm = PointsTo[UInt32]()
    var cell = PCell[UInt32](perm)
    prove(perm.id() == cell.id() and perm.is_uninit())
    cell.put(perm, 5)
    prove(perm.is_init() and perm.value() == 5)
    var x = cell.replace(perm, 7)
    prove(x == 5)
    incr(cell, perm)
    var t = cell.borrow(perm)
    prove(t == 8)
    var y = cell.take(perm)
    prove(y == 8 and perm.is_uninit())
    cell.put(perm, 9)
    print(x, t, y, cell^.into_inner(perm^))
