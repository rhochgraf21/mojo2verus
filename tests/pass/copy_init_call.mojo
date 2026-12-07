# `T(copy=x)` with a field-wise copy initializer: the struct's copy, as `x.copy()`.
struct Box(Copyable):
    var data: List[Int]

    @ensures(len(self.data) == 0)
    def __init__(out self):
        self.data = List[Int]()

    def __init__(out self, *, copy: Self):
        self.data = copy.data.copy()


@ensures(len(result.data) == 0)
def dup() -> Box:
    var b = Box()
    var c = Box(copy=b)
    return c^
