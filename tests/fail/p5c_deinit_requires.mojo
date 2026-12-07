# expect-error: precondition not satisfied
# A token's destructor has a precondition: consuming it without establishing it fails.
@ghost
@explicit_destroy("tickets must be redeemed")
struct Ticket(Movable, not Deinitable):
    var n: Int

    @ensures(self.n == n)
    def __init__(out self, n: Int):
        self.n = n

    @requires(self.n > 0)
    def redeem(deinit self):
        pass


def main():
    var t = Ticket(0)
    t^.redeem()
