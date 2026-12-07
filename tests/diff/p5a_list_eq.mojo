# Executable `==` / `!=` on Lists of integers or Bool: a generated, verified element-wise helper.
def same(a: List[Int], b: List[Int]) -> Bool:
    return a == b


@ensures(not result)
def differs() -> Bool:
    var a: List[UInt8] = [1, 2, 3]
    var b: List[UInt8] = [1, 2, 4]
    prove(a[2] != b[2])  # the witness that the lists differ (as in Verus)
    return a == b


def main():
    var a: List[Int] = [1, 2, 3]
    var b: List[Int] = [1, 2, 3]
    var c = a.copy()
    c.append(4)
    var eq = a == b
    prove(eq)
    prove(a != c)
    var p: List[Bool] = [True, False]
    var q: List[Bool] = [True, False]
    prove(p == q)
    print(eq, a == c, a != c, same(a, c), differs(), p == q)
