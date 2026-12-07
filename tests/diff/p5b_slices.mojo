# Slices and Spans against `mojo run`: aliasing windows, writes through spans, copy_from, fill, iteration,
# membership, equality, subspans and Arrays as bases.
def show(s: Span[Int, _]):
    var line = String("")
    for x in s:
        line += String(x) + " "
    print(line)


def main():
    var xs: List[Int] = [0, 1, 2, 3, 4, 5, 6, 7]
    var a = xs[1:5]
    var b = a[2:4]
    b[0] = 30
    a[0] = 10
    prove(xs[3] == 30 and xs[1] == 10)
    show(xs)
    var ys: List[Int] = [9, 8]
    var d = xs[6:]
    d.copy_from(ys)
    show(xs)
    var e = Span(xs)[0:3]
    e.fill(-1)
    show(xs)
    var w = xs[2:6]
    print(len(w), 30 in w, 7 in w, w == xs[2:6], w == ys)
    var arr: Array[Int, 3] = [4, 5, 6]
    var s = Span(arr)
    s[1] = 50
    print(arr[0], arr[1], arr[2], len(s))
    show(arr)
