@spec
def all_small(xs: List[Int], n: Int) -> Bool:
    return forall(Int, lambda i: implies(0 <= i and i < n, xs[i] >= 0 and xs[i] <= 100))


@requires(len(xs) <= 1000)
@requires(all_small(xs, len(xs)))
@ensures(result >= 0 and result <= 100 * len(xs))
def sum_list(xs: List[Int]) -> Int:
    var s = 0
    for i in range(len(xs)):
        invariant(s >= 0 and s <= 100 * i)
        s += xs[i]
    return s


def main():
    var xs: List[Int] = [1, 2, 3]
    xs.append(4)
    xs[0] = 10
    print(sum_list(xs))
