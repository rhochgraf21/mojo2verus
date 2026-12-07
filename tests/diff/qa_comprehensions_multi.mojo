# check-flags: --wrapping
# Set and dict comprehensions, and comprehensions with several clauses, in executable code: nested loops in
# clause order (iterable, condition, key, then element), observed through prints in the key and value.
# The loops state only their bounds, so nothing is proved about the result's contents.

def fib(n: Int) -> Int:
    if n < 2:
        return 1
    var a = 2
    var b = 3
    for _ in range(n - 2):
        (a, b) = (b, a + b)
    return a


def key(x: Int) -> Int:
    print("key", x)
    return x % 2


def val(x: Int) -> Int:
    print("val", x)
    return x * 10


def main() raises:
    var fibs = {fib(x) for x in range(6)}
    print(len(fibs), 1 in fibs, 8 in fibs, 4 in fibs)
    var sq = {x: x * x for x in range(3)}
    print(len(sq), sq[0], sq[1], sq[2])
    var lengths: Dict[String, Int] = {k: k.byte_length() for k in ["one", "two", "three", "four"]}
    print(lengths["one"], lengths["three"], lengths["four"])
    var products = [(x, y, x * y) for x in range(3) for y in range(3) if (x + y) % 2 == 0]
    if len(products) > 4:  # (the loops prove no length: nothing is known about the result's contents)
        print(len(products), products[4][2])
    var d = {key(x): val(x) for x in [1, 2, 3]}
    print(len(d), d[1], d[0])
    var xs = [1, 2, 3]
    var pairs = [a * 10 + b for a in xs if a > 1 for b in range(a) if b != 1]
    print(pairs)
    var squares = [x * x for x in [0, 1, 2, 3, 4] if x % 2 == 0]  # over a literal: evaluated once
    var r = List(range(2, 6))  # the Ints of the range
    print(squares, r, comptime (fib(10)))  # `comptime (f())` of a function without effects
