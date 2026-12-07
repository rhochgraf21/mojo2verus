# verus-test: loops.rs::for_loop_history
# verus-expect: ok
# `w@ == y.history()` -> `w == v[:loop_index()]` (the elements already visited).
def test_basic():
    var v: List[UInt8] = [1, 2, 3, 4, 5, 6]
    var w: List[UInt8] = []
    for x in v:
        invariant(w == v[:loop_index()])
        w.append(x)
    prove(len(w) == len(v))
    prove(w == v)
