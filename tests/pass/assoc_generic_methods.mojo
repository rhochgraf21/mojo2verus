trait HasSize:
    comptime Unit: Copyable & Defaultable
    comptime SCALE: Int

    @ensures(result >= 0)
    def size(self) -> Int:
        ...


@fieldwise_init
struct Bag(HasSize, Copyable):
    comptime Unit = Int
    comptime SCALE = 10
    var n: Int

    @requires(self.n >= 0 and self.n <= 1000)
    @ensures(result == self.n * Self.SCALE)
    def size(self) -> Int:
        return self.n * Self.SCALE

    @requires(self.n + k <= 1000 and self.n + k >= -1000)
    @ensures(result == self.n + k)
    def plus[k: Int](self) -> Int:
        return self.n + k

    @ensures(result == y)
    def same[T: Copyable](self, y: T) -> T:
        return y.copy()


@requires(a.n >= 0 and a.n <= 1000 and b.n >= 0 and b.n <= 1000)
@ensures(result >= T.SCALE)
def total[T: HasSize](a: T, b: T) -> Int:
    return a.size() + b.size() + T.SCALE


@ensures(result == 0)
def unit_of[T: HasSize](a: T) -> T.Unit:
    return T.Unit()


def main():
    var b = Bag(2)
    print(total(Bag(2), Bag(3)), unit_of(b))
    print(b.plus[5](), b.plus[-1](), b.same(9), b.same(True))
