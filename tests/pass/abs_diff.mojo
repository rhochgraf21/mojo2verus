@requires(a >= 0 and b >= 0)
@ensures(result >= 0)
@ensures(result == (a - b if a > b else b - a))
def abs_diff(a: Int, b: Int) -> Int:
    if a > b:
        return a - b
    else:
        return b - a
