# expect-stage: verus
# A `mut` argument of an opaque stdlib function may come back with any value: after `shuffle`, nothing is known
# about the list, not even its length.
from std.random import shuffle


def main():
    var xs: List[Int] = [1, 2, 3]
    shuffle(xs)
    assert len(xs) == 3
