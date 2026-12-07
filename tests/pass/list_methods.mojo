def main():
    var xs: List[Int] = [1, 2, 3]
    xs.insert(1, 9)
    prove(len(xs) == 4 and xs[1] == 9 and xs[2] == 2)
    var y = xs.pop(0)
    prove(y == 1 and len(xs) == 3 and xs[0] == 9)
    var zs: List[Int] = [7, 8]
    xs.extend(zs^)
    prove(len(xs) == 5 and xs[4] == 8)
    prove(8 in xs)
    xs.clear()
    prove(len(xs) == 0)
    print(y, len(xs))
