# check-flags: --wrapping
# Comptime values that are not integers: struct members (`comptime NEGATIVE = Sentiment(0)`) and local List and
# String values (read through `materialize[...]()`), substituted at each use because they are pure.
# `comptime if conforms_to(T, Trait)` in a generic body, and expression statements whose value is dropped.
@fieldwise_init
struct Sentiment(ImplicitlyCopyable, Equatable):
    var v: Int

    comptime NEGATIVE = Sentiment(0)
    comptime POSITIVE = Sentiment(1)

    def __eq__(self, other: Self) -> Bool:
        return self.v == other.v


def describe[T: AnyType](x: Int) -> Int:
    comptime if conforms_to(T, Writable):
        return x + 1
    else:
        return x


def main():
    comptime primes: List[Int] = [2, 3, 5, 7]
    comptime greeting = "hi"
    var s = 0
    var ps = materialize[primes]()
    for p in ps:
        s += p
    print(s, len(materialize[primes]()), greeting)
    print(describe[Int](1), describe[Sentiment](1))
    var m = Sentiment.NEGATIVE
    print(m == Sentiment.POSITIVE, m.v)
    42
