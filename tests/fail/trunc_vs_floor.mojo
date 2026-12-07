# expect-error: postcondition not satisfied
# `/` on Int truncates in Mojo 1.2, unlike `//`.
@ensures(result == -4)
def neg_trunc() -> Int:
    var a = -7
    return a / 2
