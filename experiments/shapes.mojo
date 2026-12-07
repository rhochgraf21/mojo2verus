comptime N = 10

@fieldwise_init
struct P(Copyable, Movable):
    var x: Int
    def get(self) -> Int:
        return self.x
    def bump(mut self):
        self.x += 1

@requires(n >= 0 and n < N)
@ensures(result >= 0)
def f(n: Int) -> Int:
    var s = 0
    while s < n:
        invariant(s <= n)
        s += 1
    for i in range(n):
        prove(i < n, by=nonlinear)
        if not (i == 3) or s >= 2:
            break
    var xs: List[Int] = [1, 2]
    var y = xs[0] + f(n - 1) if n > 0 else -n ** 2
    var q = P(x=1)
    var r = q^
    return a < b <= c
