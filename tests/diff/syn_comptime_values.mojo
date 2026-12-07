# Module-level comptime values that are not integers (a struct, a List, a call of a pure function): substituted at
# each use, which is the same value because evaluating them has no effect.
@fieldwise_init
struct Sentiment(ImplicitlyCopyable, Equatable):
    var v: Int

    def __eq__(self, other: Self) -> Bool:
        return self.v == other.v


comptime NEGATIVE = Sentiment(0)
comptime POSITIVE = Sentiment(1)
comptime primes: List[Int] = [2, 3, 5, 7, 11, 13]


@requires(x < 100)
def add_one(x: Int) -> Int:
    return x + 1


comptime ten = add_one(9)


def main():
    var s = POSITIVE
    print(s == POSITIVE, s == NEGATIVE, NEGATIVE.v)
    var p = materialize[primes]()
    print(len(p), p[3], ten)
