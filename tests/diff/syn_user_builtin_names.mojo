# User functions named like builtins the translator resolves after user definitions (`min`, `len`, `range`, ...)
# are the user's: here `min` returns the larger value and `range` a List, iterated by an ordinary `for` loop.
@ensures(result >= a and result >= b)
def min(a: Int, b: Int) -> Int:
    if a >= b:
        return a
    return b


@requires(n < 100)
def range(n: Int) -> List[Int]:
    var out: List[Int] = []
    out.append(n)
    out.append(n + 1)
    return out^


def main():
    print(min(3, 9))
    var xs = range(5)
    for x in xs:
        print(x)
