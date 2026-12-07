# A linear ghost token: created, borrowed, updated through a `mut` borrow, moved and consumed. Mojo checks
# that it is never copied or dropped (@explicit_destroy); Verus checks the ghost field facts (a tracked struct).
@ghost
@explicit_destroy("tickets must be redeemed")
struct Ticket(Movable, not Deinitable):
    var n: Int

    @ensures(self.n == n)
    def __init__(out self, n: Int):
        self.n = n

    @ensures(self.n == old(self).n + 1)
    def bump(mut self):
        self.n += 1

    @requires(self.n > 0)
    def redeem(deinit self):
        pass


@requires(t.n == 3)
def use_it(t: Ticket) -> Int:
    return 7


@requires(t.n > 0)
def take_it(var t: Ticket):
    t^.redeem()


@ensures(result.n == 3)
def mk() -> Ticket:
    return Ticket(3)


@ensures(t.n == old(t).n + 1)
def bump_it(mut t: Ticket):
    t.bump()


def main():
    var t = Ticket(2)
    t.bump()
    print(use_it(t))
    bump_it(t)
    prove(t.n == 4)
    take_it(t^)
    var u = mk()
    u^.redeem()
