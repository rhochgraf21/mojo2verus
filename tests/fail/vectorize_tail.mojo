# expect-error: precondition not satisfied
# The body assumes aligned indices, but vectorize calls body[1](i) for the tail (i = 8, 9 here).
from std.algorithm import vectorize


def main():
    var hits = 0

    @invariant(hits >= 0 and hits <= i)
    @requires(i % 4 == 0 and hits >= 0 and hits <= i)
    @ensures(hits == old(hits) + 1)
    def body[width: Int](i: Int) {mut hits}:
        hits += 1

    vectorize[4](10, body)
    print(hits)
