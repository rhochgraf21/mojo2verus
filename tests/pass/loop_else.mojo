@requires(len(xs) < 1000)
@ensures(result == -1 or (0 <= result and result < len(xs)))
def find(xs: List[Int], t: Int) -> Int:
    var r = -1
    var k = 0
    for x in xs:
        invariant(r == -1 and k == loop_index())
        if x == t:
            r = k
            break
        k += 1
    else:
        r = -1
    return r


def main():
    var xs: List[Int] = [3, 1, 4]
    print(find(xs, 4), find(xs, 9))
    var i = 0
    while i < 3:
        decreases(3 - i)
        i += 1
    else:
        print("while else ran", i)
