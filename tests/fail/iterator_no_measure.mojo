# expect-error: has no @measure
# expect-stage: translate
@fieldwise_init
struct Count(Iterator, Copyable):
    comptime Element = Int
    var i: Int
    var n: Int

    def __next__(mut self) raises StopIteration -> Int:
        if self.i >= self.n:
            raise StopIteration()
        self.i += 1
        return self.i


@fieldwise_init
struct Wrap(Copyable):
    var n: Int

    def __iter__(self) -> Count:
        return Count(0, self.n)


def main():
    for x in Wrap(3):
        print(x)
