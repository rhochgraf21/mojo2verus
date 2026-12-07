from std.algorithm import vectorize


@requires(n >= 0 and n <= 1000)
@ensures(len(result) == n)
@ensures(forall(Int, lambda j: implies(0 <= j and j < n, result[j] == j * 3)))
def triples(n: Int) -> List[Int]:
    var xs: List[Int] = []
    for i in range(n):
        invariant(len(xs) == i)
        xs.append(0)

    # `i` in @invariant is the next index vectorize will hand to the body.
    @invariant(len(xs) == n)
    @invariant(forall(Int, lambda j: implies(0 <= j and j < i, xs[j] == j * 3)))
    @requires(0 <= i and i + width <= len(xs) and len(xs) <= 1000)
    @ensures(len(xs) == len(old(xs)))
    @ensures(forall(Int, lambda j: implies(0 <= j and j < i, xs[j] == old(xs)[j])))
    @ensures(forall(Int, lambda j: implies(i <= j and j < i + width, xs[j] == j * 3)))
    def body[width: Int](i: Int) {mut xs}:
        var before = ghost(xs)
        for j in range(width):
            invariant(len(xs) == len(before))
            invariant(forall(Int, lambda q: implies(0 <= q and q < i, xs[q] == before[q])))
            invariant(forall(Int, lambda q: implies(i <= q and q < i + j, xs[q] == q * 3)))
            xs[i + j] = (i + j) * 3

    vectorize[4](n, body)
    return xs^


def main():
    var t = triples(10)
    print(len(t), t[0], t[5], t[9])
