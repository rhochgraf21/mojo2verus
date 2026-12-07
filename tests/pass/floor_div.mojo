# Mojo `//` floors and `%` takes the sign of the divisor; `/` on Int truncates.
@ensures(result == -4)
def neg_floor() -> Int:
    var a = -7
    return a // 2


@ensures(result == 1)
def neg_mod() -> Int:
    var a = -7
    return a % 2


@ensures(result == -3)
def neg_trunc() -> Int:
    var a = -7
    return a / 2


@requires(b > 0)
@ensures(result >= 0 and result < b)
def mod_range(a: Int, b: Int) -> Int:
    return a % b
