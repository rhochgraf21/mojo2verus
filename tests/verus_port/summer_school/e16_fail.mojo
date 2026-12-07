# verus-test: summer_school.rs::e16_fail
# verus-expect: fail 1
@spec
def is_even(x: int) -> Bool:
    return x // 2 * 2 == x


@proof
@requires(is_even(x))
@ensures(result * 2 == x)  # FAILS
def explain_even_numbers(x: int) -> int:
    return x // 3
