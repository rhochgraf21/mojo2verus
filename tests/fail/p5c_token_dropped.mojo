# expect-error: abandoned without being explicitly destroyed
# A linear token cannot be dropped (Mojo's @explicit_destroy check on the erased program).
@ghost
@explicit_destroy("tickets must be redeemed")
struct Ticket(Movable, not Deinitable):
    var n: Int

    def __init__(out self, n: Int):
        self.n = n

    def redeem(deinit self):
        pass


def main():
    var t = Ticket(1)
    print(1)
