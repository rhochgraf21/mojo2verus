# verus-test: triggers.rs::test_arith_and_ord
# verus-expect: reject
@proof
@ensures(forall(nat, lambda a, b, c: trigger(a + b <= c)))
def quant():
    assume(False)
