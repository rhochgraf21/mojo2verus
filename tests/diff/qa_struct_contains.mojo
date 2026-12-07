# `x in s` / `x not in s` on a struct with `__contains__` calls the method (a user struct here; opaque stdlib
# structs such as Interval take the same path).
from std.collections.interval import Interval


@fieldwise_init
struct Range(Copyable, Movable):
    var lo: Int
    var hi: Int

    def __contains__(self, x: Int) -> Bool:
        return self.lo <= x and x < self.hi


def main():
    var r = Range(2, 5)
    var k = 4
    print(3 in r, k in r, 7 in r, 1 not in r)
    prove(k in r)
    if String("ab").byte_length() > 100:
        var i = Interval[Int](1, 5)
        print(3 in i)
