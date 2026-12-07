# expect-stage: verus
# debug_assert is a proof obligation, like `assert`: without a precondition, `0 <= i < len(xs)` is not proved.
def get(xs: List[Int], i: Int) -> Int:
    debug_assert(0 <= i < len(xs), "index out of range")
    return xs[i]


def main():
    var xs: List[Int] = [1, 2]
    print(get(xs, 1))
