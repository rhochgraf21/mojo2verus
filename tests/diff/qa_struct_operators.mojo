# check-flags: --wrapping
# Struct operators: `-x` / `+x` call `__neg__` / `__pos__`; `a + b` calls `a.__add__(b)`, or `b.__radd__(a)` when
# only the right operand defines it; `a += b` calls `__iadd__` (never `__add__`; without it Mojo rejects
# `+=`). @fieldwise_init next to a custom `__init__` keeps the field-wise one. `"...".format(...)`.

@fieldwise_init
struct V(Copyable, Writable):
    var x: Int
    var y: Int

    def __init__(out self, x: Int):
        self.x = x
        self.y = 0

    def __neg__(self) -> Self:
        return Self(-self.x, -self.y)

    def __pos__(self) -> Self:
        return self.copy()

    def __add__(self, o: Self) -> Self:
        print("add")
        return Self(self.x + o.x, self.y + o.y)

    def __add__(self, k: Int) -> Self:
        return Self(self.x + k, self.y + k)

    def __radd__(self, k: Int) -> Self:
        print("radd")
        return Self(self.x + 100 * k, self.y)

    def __iadd__(mut self, o: Self):
        print("iadd")
        self.x += 10 * o.x

    def __sub__(self, o: Self) -> Self:
        return Self(self.x - o.x, self.y - o.y)

    def write_to(self, mut writer: Some[Writer]):
        writer.write("V(", self.x, ", ", self.y, ")")


def main():
    var a = V(1, 2)
    var b = V(3)
    print(-a, +b, a + b, a + 5, 2 + a)
    a += b
    print(a)
    var c = V(10, 10) - V(1, 1)
    print(c)
    print("{0}-{1}-{0}".format("x", 7), "{} and {}".format(True, a))
