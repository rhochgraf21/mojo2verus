# expect-stage: verus
# The place a `ref` result names is bounds-checked: `first` of a possibly empty List does not verify (Mojo aborts).


def first(ref xs: List[Int]) -> ref[xs[0]] Int:
    return xs[0]


def main():
    var xs: List[Int] = [5, 6]
    print(first(xs))
