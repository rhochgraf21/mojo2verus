trait Shape:
    def area(self) -> Int:
        ...
    def double_area(self) -> Int:
        return self.area() * 2

@fieldwise_init
struct Sq(Shape, Copyable):
    var s: Int
    def area(self) -> Int:
        return self.s * self.s

@fieldwise_init
struct Box[T: Copyable & Deinitable](Copyable):
    var item: Self.T
    def get(self) -> Self.T:
        return self.item.copy()

def total[T: Shape](a: T, b: T) -> Int:
    return a.area() + b.double_area()

def rep[n: Int](x: Int) -> Int:
    var s = 0
    comptime for i in range(n):
        s += x
    comptime if n > 2:
        s += 1000
    comptime assert n >= 0, "n must be nonneg"
    return s

def ident[T: Copyable](x: T) -> T:
    return x.copy()

def main():
    print(total(Sq(2), Sq(3)))
    print(rep[3](5), rep[1](5))
    var b = Box[Int](7)
    print(b.get(), ident(4), ident[Int](5))
    comptime K = 3 * 4
    print(K)
