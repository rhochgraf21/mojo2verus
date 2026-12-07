# check-flags: --wrapping
# Comprehensions over range(...), and with two names over enumerate(xs) / zip(xs, ys) (desugared to an index
# range); the element spec is exact when there is no filter.


def squares(n: Int) -> List[Int]:
    return [i * i for i in range(n) if i < 3037000499]


def main():
    var xs: List[Int] = [5, 6, 7]
    var ys: List[Int] = [10, 20]
    print([i * 2 for i in range(4)], [i for i in range(2, 6) if i % 2 == 1], [i for i in range(5, 2)])
    print([i + x for i, x in enumerate(xs)], [a * b for a, b in zip(xs, ys)], [x for i, x in enumerate(xs) if i != 1])
    var names: List[Bool] = [True, False, True]
    print([String("X") if v else String(".") for i, v in enumerate(names)], squares(4))
