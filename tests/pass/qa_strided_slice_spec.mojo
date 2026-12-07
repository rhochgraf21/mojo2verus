# A strided slice in a specification means what the executable one computes (here through the automatic spec
# twin of `evens`): `xs[::2]` of [1, 2, 3] is [1, 3].


def evens(xs: List[Int]) -> List[Int]:
    return xs[::2]


def main():
    var xs: List[Int] = [1, 2, 3]
    print(evens(xs))
