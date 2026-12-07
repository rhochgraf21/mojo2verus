struct Meters(Copyable):
    var v: Int

    @ensures(self.v == v)
    @implicit
    def __init__(out self, v: Int):
        self.v = v


@ensures(result == m.v)
def len_m(m: Meters) -> Int:
    return m.v


@fieldwise_init
struct Item(Copyable):
    var w: Int
    var tags: List[Int]


struct Res:
    var n: Int

    def __init__(out self):
        self.n = 0

    def __enter__(mut self) -> Int:
        print("open")
        return 1

    def __exit__(mut self):
        print("close")

    def __exit__(mut self, e: Error) raises -> Bool:
        print("close after", e)
        return True


def risky(x: Int) raises -> Int:
    if x > 2:
        raise "too big"
    return x


@requires(-1000 < lo and lo < 1000 and -1000 < hi and hi < 1000 and -10 < st and st < 10)
def count(lo: Int, hi: Int, st: Int) -> Int:
    var c = 0
    for i in range(lo, hi, st):
        invariant(0 <= c and c <= 3000)
        if c < 3000:
            c += 1
    return c


@ensures(result == x)
def peek(ref x: Int) -> Int:
    return x


def main() raises:
    print(len_m(42))
    print(count(0, 10, 3), count(10, 0, -4), count(0, 10, 0), count(5, 5, 1))
    var xs: List[Int] = [1, 2, 3]
    for ref x in xs:
        invariant(forall(Int, lambda i: implies(0 <= i and i < loop_index(), 0 <= xs[i] and xs[i] <= 30)))
        invariant(forall(Int, lambda i: implies(loop_index() <= i and i < len(xs), 0 <= xs[i] and xs[i] <= 3)))
        x = x * 10
    print(xs[0], xs[1], xs[2])
    var items: List[Item] = [Item(1, [7]), Item(2, [8, 9])]
    items[1].w = 5
    print(items[0].w, items[1].w, len(items[1].tags), items[1].tags[1])
    var total = 0
    for it in items:
        invariant(0 <= total and total <= 100 * loop_index())
        if it.w < 100 and it.w >= 0:
            total += it.w
    print(total)
    var n = 0
    while n < 10:
        decreases(10 - n)
        try:
            var r = risky(n)
            if r == 2:
                break
        except e:
            print("never")
        finally:
            print("finally", n)
        n += 1
    print("n", n)
    with Res() as v:
        print("in with", v)
        _ = risky(5)
        print("not reached")
    print("after with", peek(n))
