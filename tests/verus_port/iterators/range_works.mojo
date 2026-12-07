# verus-test: iterators.rs::range_works
# verus-expect: ok
# `vec![]` is `var v: List[Int] = []`; `for i in iter: 0..4` is `for i in range(4)`; `iter.index()` is `loop_index()`.
def test():
    var v: List[Int] = []
    for i in range(4):
        invariant(len(v) == loop_index())
        invariant(loop_index() <= 4)
        prove(i < 4)
        v.append(i)
    prove(len(v) == 4)
