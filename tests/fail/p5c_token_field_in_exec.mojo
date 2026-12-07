# expect-error: ghost token
# A token's fields are ghost: executable code cannot read them.
@ghost
struct Ticket(Movable):
    var n: Int

    def __init__(out self, n: Int):
        self.n = n


def main():
    var t = Ticket(1)
    print(t.n)
