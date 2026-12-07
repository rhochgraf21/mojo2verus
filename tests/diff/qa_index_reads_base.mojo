# Found by tests/qa/fuzz.py: a mutable element place whose index reads the same list (`m[i % len(m)].append(x)`)
# translated to Rust that borrowed the list mutably before computing the index (it did not compile).
@fieldwise_init
struct P(Copyable):
    var a: Int

    @requires(self.a < 100)
    def bump(mut self):
        self.a += 1


def main():
    var m: List[List[Int]] = [[1], [2, 3]]
    m[7 % len(m)].append(4)
    m[len(m) - 1][len(m[1]) - 1] = 9
    print(len(m[0]), len(m[1]), m[1][2])
    var xs: List[Int] = [5, 6, 7]
    xs[len(xs) - 1] = xs[0] + xs[len(xs) - 1]
    print(xs[2])
    var ps: List[P] = [P(1), P(2)]
    ps[len(ps) - 1].bump()
    print(ps[1].a)
