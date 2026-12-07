# A rolling hash that relies on UInt64 wrap-around (Mojo's default semantics).
@spec
@decreases(n)
@recommends(0 <= n and n <= len(xs))
def poly(xs: List[UInt8], n: Int) -> int:
    if n <= 0:
        return 0
    return UInt64(UInt64(poly(xs, n - 1) * 31) + UInt64(xs[n - 1]))


@wrapping
@ensures(result == poly(xs, len(xs)))
def hash(xs: List[UInt8]) -> UInt64:
    var h: UInt64 = 0
    for i in range(len(xs)):
        invariant(h == poly(xs, i))
        h = h * 31 + UInt64(xs[i])
    return h


@wrapping
@ensures(result == Int8(a + b))
def add8(a: Int8, b: Int8) -> Int8:
    return a + b


@wrapping
@ensures(result == Int(-x))
def neg(x: Int) -> Int:
    return -x


@wrapping
@ensures(implies(b == 0, result == 0))
@ensures(implies(b == 1, result == a))  # strengthened after tests/qa/mutate.py
@requires(not (a == Int.MIN and b == -1))  # Mojo's MIN // -1 varies with context (tests/qa/fuzz.py)
def div(a: Int, b: Int) -> Int:
    return a // b


def main():
    var xs: List[UInt8] = [104, 101, 108, 108, 111, 255, 255, 255, 255, 255, 255, 255, 255, 255]
    print(hash(xs))
    print(add8(100, 100), neg(Int.MIN), div(7, 0), div(-7, 2))
