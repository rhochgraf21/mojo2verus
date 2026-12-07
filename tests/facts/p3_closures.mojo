from std.collections import Set
def apply[f: def(Int) thin -> Int](x: Int) -> Int:
    return f(x)

def twice(x: Int) -> Int:
    return x * 2

def apply_closure(f: Some[def(Int) -> Int], x: Int) -> Int:
    return f(x)

def peek(ref x: Int) -> Int:
    return x

struct Meters(Copyable):
    var v: Int
    @implicit
    def __init__(out self, v: Int):
        self.v = v

def len_m(m: Meters) -> Int:
    return m.v


def main():
    var k = 10
    def add_k(y: Int) {k} -> Int:
        return y + k
    var total = 0
    def acc(y: Int) {mut total}:
        total += y
    acc(3)
    acc(4)
    print(add_k(1), total)
    print(apply[twice](5))
    var lam = lambda (z: Int) -> Int: z + k
    print(lam(2), apply_closure(lam, 3))
    var n = 5
    print(n, peek(n))
    print(len_m(42))
    var x = 3
    match x:
        case 1:
            print("one")
        case 2 | 3:
            print("two or three")
        case _:
            print("other")
    var o: Optional[Int] = 9
    match o:
        case .Some(v):
            print("some", v)
        case .None:
            print("none")
    var d = Dict[Int, Int]()
    d[1] = 10
    d[2] = 20
    print(len(d), 1 in d, 3 in d, d.get(2).or_else(-1), d.get(5).or_else(-1))
    var xs: List[Int] = [1, 2, 3, 4]
    var sq: List[Int] = [v * v for v in xs]
    var ev: List[Int] = [v for v in xs if v % 2 == 0]
    print(len(sq), sq[3], len(ev), ev[0])
    var s = Set[Int]()
    s.add(3)
    print(3 in s, 4 in s, len(s))
