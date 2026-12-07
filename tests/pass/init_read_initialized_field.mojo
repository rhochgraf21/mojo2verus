# `__init__` may read a field it has already initialized (Mojo checks the order; P26): `self.y = self.x + 1`.
struct P:
    var x: Int
    var y: Int

    @requires(v < 100)
    @ensures(self.y == v + 1)
    def __init__(out self, v: Int):
        self.x = v
        self.y = self.x + 1


def main():
    var p = P(4)
    print(p.y)
