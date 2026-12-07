# check-flags: --wrapping
# `for x in f()`: the iterable is evaluated once and kept for the loop (a fresh local), as in Mojo.
def make(n: Int) -> List[Int]:
    var out = List[Int]()
    for i in range(n):
        out.append(i * i)
    return out^


def main():
    var total = 0
    for x in make(4):
        total += x
        print(x)
    comptime primes: List[Int] = [2, 3, 5]
    for p in materialize[primes]():
        print(p)
    print(total)
