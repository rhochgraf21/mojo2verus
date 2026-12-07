# expect-error: use of uninitialized value
# A token moved away (`t^`) cannot be used again (Mojo's move checker; Verus would reject it too).
@ghost
struct Ticket(Movable):
    var n: Int

    def __init__(out self, n: Int):
        self.n = n


def take(var t: Ticket):
    pass


def main():
    var t = Ticket(1)
    take(t^)
    take(t^)
