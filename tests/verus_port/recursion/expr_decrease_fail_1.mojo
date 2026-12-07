# verus-test: recursion.rs::expr_decrease_fail_1
# verus-expect: fail 1
@spec
@decreases(i)
def arith_sum_int(i: int) -> int:
    if i <= 0:
        return 0
    else:
        return i + arith_sum_int(i + 1)  # FAILS
