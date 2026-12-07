# verus-test: recursion.rs::expr_wrong_decreases_3
# verus-expect: fail 1
@spec
@decreases(5)
def arith_sum_int(i: int) -> int:
    if i <= 0:
        return 0
    else:
        return i + arith_sum_int(4)  # FAILS
