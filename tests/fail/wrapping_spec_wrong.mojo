# expect-error: postcondition not satisfied
# The result wraps, so the mathematical sum is not what it returns.
@wrapping
@ensures(result == a + b)
def add8(a: Int8, b: Int8) -> Int8:
    return a + b
