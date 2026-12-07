# verus-test: recursion.rs::mutually_recursive_expressions_insufficient_fuel_j
# verus-expect: fail 1
@spec
@decreases(i)
def count_down_a(i: nat) -> nat:
    if i == 0:
        return 0
    else:
        return 1 + count_down_b(i - 1)


@spec
@decreases(j)
def count_down_b(j: nat) -> nat:
    if j == 0:
        return 0
    else:
        return 1 + count_down_a(j - 1)


@proof
def count_down_properties():
    prove(count_down_a(1) == 1)


@proof
def count_down_properties_fail():
    prove(count_down_a(2) == 2)  # FAILS
