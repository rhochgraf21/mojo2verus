# verus-test: recursion.rs::mutually_recursive_expressions_insufficient_fuel_short_cycle
# verus-expect: fail 1
# `reveal_with_fuel(f, n)` is `reveal_with_fuel(f, n)` (mirrors `reveal(f)`).
@spec
@decreases(i)
def count_down_a(i: nat) -> nat:
    if i == 0:
        return 0
    elif i == 100:
        return 1 + count_down_a(i - 1)
    else:
        return 1 + count_down_b(i - 1)


@spec
@decreases(i)
def count_down_b(i: nat) -> nat:
    if i == 0:
        return 0
    else:
        return 1 + count_down_a(i - 1)


@proof
def count_down_properties():
    reveal_with_fuel(count_down_a, 2)
    prove(count_down_a(1) == 1)


# Since count_down_a calls itself directly, there is a cycle of length 1
# from count_down_a to itself, so the default fuel for count_down_a is 1,
# which is not enough for count_down_a(1) == 1 to succeed.
@proof
def count_down_properties_fail():
    prove(count_down_a(1) == 1)  # FAILS
