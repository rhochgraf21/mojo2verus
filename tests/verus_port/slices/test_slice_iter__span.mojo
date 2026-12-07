# verus-test: slices.rs::test_slice_iter
# verus-expect: ok
# Span variant: `let sl: &[u32] = &[0, 2, 4]` is a `Span` over a local list; `for x in it: sl.iter()` is
# `for x in sl`; `it.index()` is `loop_index()`; `it.seq() == seq![..]` is stated about the span;
# `seq.contains(x)` is `x in sl`.
def test():
    var arr: List[UInt32] = [0, 2, 4]
    var sl = Span(arr)

    var i: UInt = 0
    for x in sl:
        invariant(i == loop_index())
        invariant(sl == [0, 2, 4])
        prove(x in sl)
        prove(x < 5)
        prove(x % 2 == 0)
        i = i + 1
