# A field initialized on only one path of `__init__` must be rejected (Mojo rejects it first; the translation would
# not compile either).
# expect-error: is uninitialized
struct S(Movable):
    var a: Int

    def __init__(out self, c: Int):
        if c > 0:
            self.a = 1


def main():
    var s = S(3)
    print(s.a)
