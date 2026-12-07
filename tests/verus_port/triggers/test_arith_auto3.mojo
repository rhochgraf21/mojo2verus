# verus-test: triggers.rs::test_arith_auto3
# verus-expect: ok
@proof
def test(x: int):
    assume(forall(UInt32, lambda i: i >> 1 == i >> 1))
