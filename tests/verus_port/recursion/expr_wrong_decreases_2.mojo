# verus-test: recursion.rs::expr_wrong_decreases_2
# verus-expect: fail 1
@spec
@decreases(x)
def arith_sum_int(x: nat, i: int) -> int:
    if i <= 0:
        return 0
    else:
        return i + arith_sum_int(x, i - 1)  # FAILS
