# expect-error: assertion failed
@requires(len(xs) > 2)
def get(xs: List[Int], i: Int) -> Int:
    return xs[i]
