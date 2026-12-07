# verus-test: choose.rs::test1_choose_tuple_no_ascription_regression_1183
# verus-expect: ok
# `choose|i: int, j: int| P` (a tuple) is `choose(Int, lambda i, j: P)`, destructured with `[0]`/`[1]`.
@spec
def less_than(x: int, y: int) -> Bool:
    return x < y


@proof
def test_choose_succeeds2():
    prove(less_than(3, 7))  # promote i = 3, i = 7 as a witness
    var xy = ghost(choose(Int, lambda i, j: less_than(i, j)))
    prove(xy[0] < xy[1])
