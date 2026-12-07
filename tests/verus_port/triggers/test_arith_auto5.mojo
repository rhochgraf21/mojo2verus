# verus-test: triggers.rs::test_arith_auto5
# verus-expect: ok
@proof
def test(x: int):
    assume(forall(UInt32, lambda i: trigger((i // 2) >> 1) == (i // 2) >> 1))
