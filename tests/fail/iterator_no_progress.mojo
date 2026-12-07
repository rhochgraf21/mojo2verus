# expect-error: postcondition not satisfied
# __next__ forgets to advance, so the loop would never end: the measure obligation fails.
@fieldwise_init
@measure(self.n - self.i)
struct Stuck(Iterator, Copyable):
    comptime Element = Int
    var i: Int
    var n: Int

    def __next__(mut self) raises StopIteration -> Int:
        if self.i >= self.n:
            raise StopIteration()
        return self.i
