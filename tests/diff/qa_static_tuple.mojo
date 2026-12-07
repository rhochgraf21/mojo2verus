# StaticTuple[T, n] is translated as the verified Array model: construction from n values, indexing, assignment,
# len, passing to functions; proofs see the elements.
from std.utils import StaticTuple


def first(t: StaticTuple[Int, 3]) -> Int:
    return t[0]


def main():
    var t = StaticTuple[Int, 3](1, 2, 3)
    print(t[0], len(t), first(t))
    t[1] = 5
    prove(t[0] == 1 and t[1] == 5 and t[2] == 3)
    print(t[1], t[2])
