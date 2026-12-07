@fieldwise_init
@wf(self.i >= 0 and self.i <= self.n)
@measure(self.n - self.i)
struct Counter(Iterator, Copyable):
    comptime Element = Int
    var i: Int
    var n: Int

    @ensures(result >= 0 and result < old(self).n)
    @ensures(self.n == old(self).n)
    def __next__(mut self) raises StopIteration -> Int:
        if self.i >= self.n:
            raise StopIteration()
        self.i += 1
        return self.i - 1


@fieldwise_init
struct Upto(Copyable):
    var n: Int

    @requires(self.n >= 0)
    @ensures(result.n == self.n and result.i == 0)
    def __iter__(self) -> Counter:
        return Counter(0, self.n)


@requires(n >= 0 and n <= 1000)
@ensures(result >= 0)
def sum_upto(n: Int) -> Int:
    var total = 0
    for x in Upto(n):
        invariant(total >= 0)
        invariant(total <= loop_iter().i * 1000)
        invariant(loop_iter().n == n)
        total += x
    return total


def main():
    var c = 0
    for x in Upto(4):
        invariant(c >= 0 and c <= loop_iter().i)
        invariant(loop_iter().n == 4)
        print(x)
        c += 1
    else:
        print("done", c)
    print(sum_upto(5))
