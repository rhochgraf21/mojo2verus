trait Shape:
    @ensures(result >= 0)
    def area(self) -> Int:
        ...

    @requires(self.area() < 1000000)
    @ensures(result == 2 * self.area())
    def double_area(self) -> Int:
        return self.area() * 2


@wf(self.side >= 0 and self.side < 1000)
@fieldwise_init
struct Sq(Shape, Copyable):
    var side: Int

    @nonlinear
    @ensures(result == self.side * self.side)
    def area(self) -> Int:
        return self.side * self.side


@fieldwise_init
struct Box[T: Copyable & Deinitable](Copyable):
    var item: Self.T

    def get(self) -> Self.T:
        return self.item.copy()


@requires(a.area() < 10000 and b.area() < 10000)
def total[T: Shape](a: T, b: T) -> Int:
    return a.area() + b.double_area()


@requires(-1000 < x and x < 1000)
@ensures(result == n * x + (1000 if n > 2 else 0))
def rep[n: Int](x: Int) -> Int:
    var s = 0
    comptime for i in range(n):
        s += x
    comptime if n > 2:
        s += 1000
    comptime assert n >= 0, "n must be nonneg"
    return s


@ensures(result == x)
def ident[T: Copyable](x: T) -> T:
    return x.copy()


def main():
    print(total(Sq(2), Sq(3)))
    print(rep[3](5), rep[1](5))
    var b = Box[Int](7)
    print(b.get(), ident(4), ident[Int](5))
    comptime K = 3 * 4
    print(K)
