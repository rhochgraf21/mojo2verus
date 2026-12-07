# debug_assert(cond, msg) is a proof obligation, like `assert`: proved, it cannot fire whether or not the build
# checks it.
@requires(0 <= i and i < len(xs))
def get(xs: List[Int], i: Int) -> Int:
    debug_assert(0 <= i < len(xs), "index out of range")
    return xs[i]


def main():
    var xs: List[Int] = [1, 2]
    print(get(xs, 1))
