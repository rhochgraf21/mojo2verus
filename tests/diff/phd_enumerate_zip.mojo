# check-flags: --wrapping
# Phase D: `for i, x in enumerate(xs)` and `for a, b in zip(xs, ys)` over List variables, as index loops whose names
# are references to the elements; zip stops at the shorter List.
def main():
    var xs: List[Int] = [10, 20, 30]
    var names: List[String] = ["a", "b"]
    var total = 0
    for i, x in enumerate(xs):
        total += i * x
        print(i, x)
    for n, x in zip(names, xs):
        print(n, x)
    print(total)
