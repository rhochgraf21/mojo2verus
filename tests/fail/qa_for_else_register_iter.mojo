# expect-error: over the register-passable iterator
# `for ... else` over a TrivialRegisterPassable user iterator is rejected, because
# Mojo 1.2's -O3 pipeline can delete the `else` block (tests/facts/qa_for_range_else.mojo).
@fieldwise_init
@wf(self.i >= 0 and self.i <= self.n)
@measure(self.n - self.i)
struct Counter(Iterator, ImplicitlyCopyable, TrivialRegisterPassable):
    comptime Element = Int
    var i: Int
    var n: Int

    @ensures(result >= 0 and result < old(self).n)
    @ensures(self.n == old(self).n)
    @always_inline
    def __next__(mut self) raises StopIteration -> Int:
        var c = self.i
        if c == self.n:
            raise StopIteration()
        self.i = c + 1
        return c


@fieldwise_init
struct Upto(ImplicitlyCopyable, TrivialRegisterPassable):
    var n: Int

    @requires(self.n >= 0)
    @ensures(result.n == self.n and result.i == 0)
    @always_inline
    def __iter__(self) -> Counter:
        return Counter(0, self.n)


def main():
    var done = False
    var k = 0
    for x in Upto(1):
        invariant(not done)
        invariant(k == loop_iter().i and loop_iter().n == 1)
        k += 1
    else:
        done = True
    print("done", done)
