# expect-error: postcondition not satisfied
# x == x is false for NaN: nothing about float values may be assumed.
@ensures(result)
def same(x: Float64) -> Bool:
    return x == x
