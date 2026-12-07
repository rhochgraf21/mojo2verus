# verus-test: modes.rs::ghost_wrapper_assign_fail3
# verus-expect: reject
# `let mut e: bool = false; proof { e = true; }` -> `e = ghost(True)`: proof code assigning an exec variable.
def f():
    var e: Bool = False
    e = ghost(True)
