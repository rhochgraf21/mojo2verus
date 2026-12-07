# expect-error: assertion failed
# A `mut` capture changes the caller's variable; claiming otherwise fails.
def main():
    var total = 0

    @requires(total < 1000 and 0 <= y and y < 100)
    @ensures(total == old(total) + y)
    def acc(y: Int) {mut total}:
        total += y

    acc(5)
    prove(total == 0)
