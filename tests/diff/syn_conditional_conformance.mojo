# Conditional conformance (`Named where conforms_to(T, Named)`) and conditional methods: present only in the
# instantiations where the condition holds.
trait Named:
    def name(self) -> Int:
        ...


@fieldwise_init
struct Tag(Copyable, Named):
    var v: Int

    def name(self) -> Int:
        return self.v


@fieldwise_init
struct Box[T: Copyable & Deinitable](Copyable, Named where conforms_to(T, Named)):
    var x: Self.T

    def name(self) -> Int where conforms_to(Self.T, Named):
        return 7


def show[N: Named](n: N) -> Int:
    return n.name()


def main():
    print(show(Tag(3)), show(Box[Tag](Tag(4))))
    var b = Box[Int](5)
    print(b.x)
