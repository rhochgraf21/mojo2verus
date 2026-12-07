@requires(forall(Int, lambda i: implies(0 <= i and i < len(xs), xs[i] >= -1000 and xs[i] <= 1000)))
@ensures(result == map(filter(xs, lambda x: x % 2 == 0 and x > t), lambda x: x + 1))
def bumped_evens(xs: List[Int], t: Int) -> List[Int]:
    var r: List[Int] = [v + 1 for v in xs if v % 2 == 0 and v > t]
    return r^


@ensures(result == filter(xs, lambda x: x > 0))
def positives(xs: List[Int]) -> List[Int]:
    var r: List[Int] = [v for v in xs if v > 0]
    return r^


def main():
    var xs: List[Int] = [1, 2, 3, 4, 5, 6, -8]
    var r = bumped_evens(xs, 2)
    if len(r) >= 2:
        print(len(r), r[0], r[1])
    var p = positives(xs)
    print(len(p))
