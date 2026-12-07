# expect-error: postcondition not satisfied
@wf(self.lo <= self.hi)
struct Interval:
    var lo: Int
    var hi: Int

    def __init__(out self, lo: Int, hi: Int):
        self.lo = lo
        self.hi = hi
