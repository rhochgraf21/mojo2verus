# verus-test: recursion.rs::basic_correctness_expr
# verus-expect: ok
@spec
@decreases(i)
def arith_sum_nat(i: nat) -> nat:
    if i == 0:
        return 0
    else:
        return i + arith_sum_nat(i - 1)
