# verus-test: cell_lib.rs::test_cell_smoke
# verus-expect: fail 1
# `let (cell, Tracked(mut token)) = PCell::<u32>::empty()` -> `var token = PointsTo[UInt32]()` +
# `var cell = PCell[UInt32](token)`; `Tracked(&mut token)` / `Tracked(&token)` -> `token`;
# `token.view().pcell` -> `token.id()`; `mem_contents() == MemContents::Init(v)` ->
# `is_init() and value() == v`, `MemContents::Uninit` -> `is_uninit()`; the second `let x` (a
# shadowing rebinding) is a reassignment of `x`.
# Contradiction smoke test: a final `assert(false)` must fail.
from m2v import PCell, PointsTo


def test():
    var token = PointsTo[UInt32]()
    var cell = PCell[UInt32](token)
    prove(token.id() == cell.id())
    prove(token.is_uninit())

    cell.put(token, 5)
    prove(token.id() == cell.id())
    prove(token.is_init() and token.value() == 5)

    var x = cell.replace(token, 7)
    prove(token.id() == cell.id())
    prove(token.is_init() and token.value() == 7)
    prove(x == 5)

    var t = cell.borrow(token)
    prove(t == 7)

    x = cell.take(token)
    prove(token.id() == cell.id())
    prove(token.is_uninit())
    prove(x == 7)
    prove(False)  # FAILS
