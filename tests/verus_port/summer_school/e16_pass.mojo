# verus-test: summer_school.rs::e16_pass
# verus-expect: ok
# Verus `/` on int is Euclidean division; for the even-number reasoning here Mojo's floor `//` is used.
@spec
def is_even(x: int) -> Bool:
    return x // 2 * 2 == x


@proof
@requires(is_even(x))
@ensures(result * 2 == x)
def explain_even_numbers(x: int) -> int:
    return x // 2


@spec
def double(x: int) -> int:
    return x * 2


@spec
def alternate_even(x: int) -> Bool:
    return exists(Int, lambda twocount: double(twocount) == x)


@proof
@ensures(is_even(x) == alternate_even(x))
def even_definitions_are_equivalent(x: int):
    prove(double(x // 2) == x // 2 * 2)
