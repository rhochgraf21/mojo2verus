@spec
def bounded(xs: List[Int]) -> Bool:
    return forall(Int, lambda i: implies(0 <= i and i < len(xs), 0 <= xs[i] and xs[i] <= 100))


@requires(len(xs) <= 1000 and bounded(xs))
@ensures(0 <= result and result <= 100 * len(xs))
def total(xs: List[Int]) -> Int:
    var s = 0
    for x in xs:
        invariant(0 <= s and s <= 100 * loop_index())
        s += x
    return s


@ensures(result == (len(xs) > 0))
def nonempty(xs: List[Int]) -> Bool:
    for x in xs:
        invariant(loop_index() == 0)
        return True
    return False


def main():
    var xs: List[Int] = [5, 10, 20]
    print(total(xs), nonempty(xs))
