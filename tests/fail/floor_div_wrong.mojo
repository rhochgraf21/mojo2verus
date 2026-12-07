# expect-error: postcondition not satisfied
# Truncating expectation for `//` is wrong: Mojo floors (P2).
@ensures(result == -3)
def neg_floor() -> Int:
    var a = -7
    return a // 2
