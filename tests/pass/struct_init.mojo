@wf(self.lo <= self.hi)
struct Interval(Copyable):
    var lo: Int
    var hi: Int

    @requires(lo <= hi)
    @ensures(self.lo == lo and self.hi == hi)
    def __init__(out self, lo: Int, hi: Int):
        self.lo = lo
        self.hi = hi

    @requires(-1000 < v and v < 1000)
    @ensures(self.lo == v and self.hi == v + 1)
    def __init__(out self, v: Int):
        self.lo = v
        self.hi = v
        self.hi += 1

    @requires(self.hi - self.lo < 1000000 and self.lo > -1000000 and self.hi < 1000000)
    @ensures(result == self.hi - self.lo)
    def width(self) -> Int:
        return self.hi - self.lo

    @ensures(result == (self.lo == other.lo and self.hi == other.hi))
    def __eq__(self, other: Self) -> Bool:
        return self.lo == other.lo and self.hi == other.hi


def main():
    var a = Interval(1, 5)
    var b = Interval(3)
    var c = a.copy()
    prove(c.lo == 1 and c.hi == 5)
    print(a.width(), b.width(), c.width(), a == c, a == b)
