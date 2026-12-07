# verus-test: recursion.rs::expr_decrease_fail_2
# verus-expect: fail 1
@spec
@decreases(i)
def arith_sum_int(x: nat, y: nat, i: int) -> int:
    if i <= 0 and x < y:
        return 0
    else:
        return i + arith_sum_int(x, y, i - 1)  # FAILS
