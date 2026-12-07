from std.utils import Variant
@fieldwise_init
struct Counter(Iterator):
    comptime Element = Int
    var i: Int
    var n: Int
    def __next__(mut self) raises StopIteration -> Int:
        if self.i >= self.n:
            raise StopIteration()
        self.i += 1
        return self.i - 1

@fieldwise_init
struct R(Copyable):
    var n: Int
    def __iter__(self) -> Counter:
        return Counter(0, self.n)

def main():
    var r = R(3)
    for x in r:
        print(x)
    var c = Counter(0, 2)
    try:
        print(c.__next__())
        print(c.__next__())
        print(c.__next__())
    except e:
        print("stop", e)
    var v = Variant[Int, Bool](True)
    print(v[Int])
