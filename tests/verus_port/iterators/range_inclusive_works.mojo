# verus-test: iterators.rs::range_inclusive_works
# verus-expect: ok
# Mojo has no inclusive ranges: `0..=4` is `range(0, 4 + 1)`; `iter.index()` is `loop_index()`. The
# invariant `i <= 5` mentions the loop variable, as in Verus.
def test():
    var v: List[Int] = []
    for i in range(0, 4 + 1):
        invariant(len(v) == loop_index())
        invariant(i <= 5)
        prove(i <= 4)
        v.append(i)
    prove(len(v) == 5)
