# expect-error: postcondition not satisfied
@ensures(result == x)
__async def inc(x: Int) -> Int:
    if x > 100:
        return x
    return x + 1
