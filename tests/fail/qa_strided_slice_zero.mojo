# expect-stage: verus
# A slice step of 0 is an error in Mojo: the step of a strided slice must be proved non-zero.


def every(xs: List[Int], k: Int) -> List[Int]:
    return xs[::k]


def main():
    var xs: List[Int] = [1, 2, 3]
    print(every(xs, 2))
