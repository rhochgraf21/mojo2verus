# expect-error: custom copy/move initializers
# A copy initializer that does more than copy each field (here, it prints) is rejected: Mojo's copy points would
# be observable, and the translation copies at its own points. A field-by-field one is the synthesized copy.


struct Loud(Copyable):
    var x: Int

    def __init__(out self, x: Int):
        self.x = x

    def __init__(out self, *, copy: Self):
        print("copied")
        self.x = copy.x


def main():
    var a = Loud(1)
    var b = a.copy()
    print(b.x)
