# verus-test: recursion.rs::mutual_expr_decrease_fail
# verus-expect: fail 2
@spec
@decreases(i)
def count_down_a(i: nat) -> nat:
    if i == 0:
        return 0
    else:
        return 1 + count_down_b(i - 1)  # FAILS


@spec
@decreases(5 - i)
def count_down_b(i: nat) -> nat:
    if i >= 5:
        return 0
    else:
        return 1 + count_down_a(i + 1)  # FAILS
