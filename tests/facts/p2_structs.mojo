struct P(Copyable):
    var x: Int
    var y: Int

    def __init__(out self, x: Int, y: Int):
        self.x = x
        self.y = y

    def __init__(out self, v: Int):
        self.x = v
        self.y = v
        self.x += 1

    def __eq__(self, other: Self) -> Bool:
        return self.x == other.x

def f(a: Int, b: Int = 10, *, c: Int = 100) -> Int:
    return a + b + c

def g(a: Int) -> Int:
    return 1

def g(a: Int, b: Int) -> Int:
    return 2

struct Ctx:
    var n: Int
    def __init__(out self):
        self.n = 0
    def __enter__(mut self) -> Int:
        print("enter")
        return 42
    def __exit__(mut self):
        print("exit")
    def __exit__(mut self, e: Error) raises -> Bool:
        print("exit err", e)
        return True

def main() raises:
    var p = P(1, 2)
    var q = P(5)
    var r = p.copy()
    print(p.x, p.y, q.x, q.y, r.x, p == r, p == q)
    print(f(1), f(1, 2), f(1, c=3), f(a=1, b=2, c=3))
    print(g(0), g(0, 0))
    with Ctx() as v:
        print("body", v)
    with Ctx() as v:
        raise "inside"
    print("after suppressed")
