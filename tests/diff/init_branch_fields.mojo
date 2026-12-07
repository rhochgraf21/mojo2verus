# A field initialized in both branches of an `if` in `__init__`.
struct S(Movable):
    var a: Int

    def __init__(out self, c: Int):
        if c > 0:
            self.a = 1
        else:
            self.a = 2


def main():
    var s = S(3)
    print(s.a)
