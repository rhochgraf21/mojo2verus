@requires(f.requires(x))
@ensures(result == f(x))
def apply[f: def(Int) thin -> Int](x: Int) -> Int:
    return f(x)


@requires(-1000 < x and x < 1000)
@ensures(result == x * 2)
def twice(x: Int) -> Int:
    return x * 2


@requires(f.requires(x))
@ensures(result == f(x))
def apply_closure(f: Some[def(Int) -> Int], x: Int) -> Int:
    return f(x)


def main():
    var k = 10
    @requires(-1000 < k and k < 1000 and -1000 < y and y < 1000)
    @ensures(result == y + k)
    def add_k(y: Int) {k} -> Int:
        return y + k
    var total = 0

    @requires(total < 1000 and 0 <= y and y < 100)
    @ensures(total == old(total) + y)
    def acc(y: Int) {mut total}:
        total += y

    acc(3)
    acc(4)
    prove(total == 7)
    print(add_k(1), total)
    print(apply[twice](5))
    var lam = lambda (z: Int) -> Int: z + k
    print(lam(2), apply_closure(lam, 3))
    k = 20
    print(add_k(1), lam(1))
