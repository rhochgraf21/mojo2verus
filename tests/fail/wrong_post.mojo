# expect-error: postcondition not satisfied
# expect-mojo: 4
@requires(n >= 0 and n < 100)
@ensures(result == n + 2)
def inc(n: Int) -> Int:
    return n + 1
