from std.collections import Set


@ensures(result == (1 if x == 1 else (23 if x == 2 or x == 3 else 0)))
def classify(x: Int) -> Int:
    var r = 0
    match x:
        case 1:
            r = 1
        case 2 | 3:
            r = 23
        case _:
            r = 0
    return r


@ensures(implies(o is None, result == -1))
@ensures(implies(o is not None and o.value() >= 0, result == o.value()))
def unwrap_or(o: Optional[Int]) -> Int:
    match o:
        case .Some(v) if v >= 0:
            return v
        case .Some(v):
            return 0
        case .None:
            return -1
    return -2


@spec
def small(xs: List[Int]) -> Bool:
    return forall(Int, lambda i: implies(0 <= i and i < len(xs), -1000 <= xs[i] and xs[i] <= 1000))


@nonlinear
@requires(small(xs) and len(xs) < 100)
@ensures(len(result) == len(xs))
@ensures(forall(Int, lambda i: implies(0 <= i and i < len(xs), result[i] == xs[i] * xs[i])))
def squares(xs: List[Int]) -> List[Int]:
    var sq: List[Int] = [v * v for v in xs]
    return sq^


def main() raises:
    for x in range(5):
        print(classify(x))
    var a: Optional[Int] = 5
    var b: Optional[Int] = -3
    var c: Optional[Int] = None
    print(unwrap_or(a), unwrap_or(b), unwrap_or(c))
    var d = Dict[Int, Int]()
    d[1] = 10
    d[2] = 20
    d[1] = 11
    prove(1 in d and 2 in d and not (3 in d))
    print(len(d), 1 in d, 3 in d, d[1], d.get(2).or_else(-1), d.get(5).or_else(-1))
    try:
        print(d[9])
    except e:
        print("missing:", e)
    var s = Set[Int]()
    s.add(3)
    s.add(3)
    print(3 in s, 4 in s, len(s))
    var xs: List[Int] = [1, -2, 3, 4]
    var sq = squares(xs)
    var ev: List[Int] = [v for v in xs if v % 2 == 0]
    print(len(sq), sq[1], sq[3], len(ev))
    if len(ev) > 0:
        print(ev[0])
