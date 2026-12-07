@requires(-1000 < a and a < 1000 and -1000 < b and b < 1000)
@ensures(result[0] == a + b and result[1] == a - b)
def sum_diff(a: Int, b: Int) -> Tuple[Int, Int]:
    return (a + b, a - b)


def main():
    var t = sum_diff(7, 3)
    print(t[0], t[1])
    var s, d = t
    prove(s == 10 and d == 4)
    s, d = d, s
    print(s, d)
    var u: Tuple[Int, Bool] = (3, True)
    print(u[0], u[1])
