# Trait aliases (`comptime Permissive = ImplicitlyCopyable & Deinitable`), nested, as bounds and in trait lists.
trait Named:
    def name(self) -> Int:
        ...


comptime Permissive = ImplicitlyCopyable & Deinitable
comptime NamedValue = Named & Permissive


@fieldwise_init
struct Tag(NamedValue):
    var v: Int

    def name(self) -> Int:
        return self.v


def show[N: NamedValue](n: N) -> Int:
    var m = n
    return m.name()


def keep[T: Permissive](x: T) -> T:
    return x


def main():
    print(show(Tag(3)), keep(5), keep(Tag(4)).v)
