# A comprehension over range(n) states its result exactly: element j is f(j).


@requires(n >= 0 and n < 1000)
@ensures(len(result) == n)
def doubles(n: Int) -> List[Int]:
    return [2 * i for i in range(n)]


def main():
    print(doubles(3))
