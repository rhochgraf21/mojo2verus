@ensures(result <= 60)
def arr_sum() -> Int:
    var a = [1, 2, 3]
    a[1] = 20
    prove(a[0] == 1 and a[1] == 20 and a[2] == 3)
    var s = 0
    for x in a:
        invariant(s >= 0 and s <= 20 * loop_index())
        s += x
    prove(len(a) == 3)
    return s


def main():
    var a = [7, 8, 9]
    print(len(a), a[2], arr_sum())
