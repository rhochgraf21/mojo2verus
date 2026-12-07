# Method overloads on the `self` convention: `(x^).which()` calls the `var self` one, a borrowed receiver the
# `ref self` one; a method's own `where` clause removes it for types that do not satisfy it. `ref self` is
# read-only. A trait's comptime default without a type (`bit_width_of[Self.Element]()`).

from std.sys.info import bit_width_of


@fieldwise_init
struct Counter(Copyable):
    var n: Int

    def which(ref self) -> Int:
        return 1

    def which(var self) -> Int where not conforms_to(Self, TrivialRegisterPassable):
        return 2


@fieldwise_init
struct CounterRegister(ImplicitlyCopyable, TrivialRegisterPassable):
    var n: Int

    def which(ref self) -> Int:
        return 1

    def which(var self) -> Int where not conforms_to(Self, TrivialRegisterPassable):
        return 2


trait Sized2:
    comptime Element: RegisterPassable
    comptime element_bitwidth = bit_width_of[Self.Element]()


@fieldwise_init
struct Sample(Sized2):
    comptime Element = Int16
    var x: Int

    def show(self):
        print(Self.element_bitwidth, self.x)


def main():
    var c1 = Counter(0)
    var c2 = Counter(0)
    print(c1.which(), (c2^).which())
    var r1 = CounterRegister(0)
    var r2 = CounterRegister(0)
    print(r1.which(), (r2^).which())
    Sample(5).show()
