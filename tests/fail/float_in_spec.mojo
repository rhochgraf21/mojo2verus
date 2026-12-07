# expect-error: floats have no specification
# expect-stage: translate
@ensures(result > x)
def bigger(x: Float64) -> Float64:
    return x + 1.0
