def find(xs: List[Int], target: Int) -> Optional[Int]:
    for i in range(len(xs)):
        if xs[i] == target:
            return i
    return None


def main():
    var xs: List[Int] = [4, 8, 15, 16, 23, 42]
    for t in range(0, 50, 7):
        var r = find(xs, t)
        if r:
            print(t, "found at", r.value())
        else:
            print(t, "missing", r.or_else(-1))
