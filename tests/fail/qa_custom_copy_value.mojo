# expect-stage: translate
# expect-error: custom copy/move initializers are not supported
# A custom copy initializer runs at each of Mojo's copy points, which are not modeled: values of `Counted` are
# rejected (the struct may still be queried with IsTriviallyCopyable).


@fieldwise_init
struct Counted(Copyable, Movable):
    var x: Int

    def __init__(out self, *, copy: Self):
        self.x = copy.x + 1


def main():
    var a = Counted(1)
    var b = a.copy()
    print(b.x)
