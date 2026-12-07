# verus-test: triggers.rs::test_arith_auto4
# verus-expect: reject
@proof
def test(x: int):
    assume(forall(UInt32, lambda i: ((i // 2) >> 1) == (i // 2) >> 1))
