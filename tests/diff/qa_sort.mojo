# sort(xs) on Lists of integers and Strings (byte order): ordered and a permutation; a proof uses the order.
def main():
    var xs: List[Int] = [3, 1, 2]
    sort(xs)
    print(xs)
    for x in reversed(xs):
        print(x)
    print(ord("a"))
    var ys: List[String] = ["b", "a"]
    sort(ys)
    print(ys)
    var zs: List[Int] = [5, -1, 5, 0]
    sort(zs)
    prove(zs[0] <= zs[1] and zs[1] <= zs[2] and len(zs) == 4)
    print(zs)
