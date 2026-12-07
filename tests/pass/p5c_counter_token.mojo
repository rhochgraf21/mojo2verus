# A token whose ghost field tracks how many times an executable loop ran: the proof connects the count with
# the token, and the token is consumed only when its count is exactly the loop's.
@ghost
@explicit_destroy("the receipt must be checked")
struct Receipt(Movable, not Deinitable):
    var count: Int

    @ensures(self.count == 0)
    def __init__(out self):
        self.count = 0

    @ensures(self.count == old(self).count + 1)
    def tick(mut self):
        self.count += 1

    @requires(self.count == n)
    def check(deinit self, n: Int):
        pass


@requires(n >= 0 and n < 1000)
@ensures(result == n)
def run(n: Int) -> Int:
    var r = Receipt()
    var done = 0
    for i in range(n):
        invariant(done == i and r.count == i)
        done += 1
        r.tick()
    r^.check(n)
    return done


def main():
    print(run(5))
