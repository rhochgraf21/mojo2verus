# Declaration forms from the manual's examples:
# - `var x = var y = var z = e` (each a copy of the next) and `ref a = var b = e` (a is b's storage)
# - `var (c, d) = t`, `var [first, *mid, last] = xs` (Mojo raises "list pattern does not match value length"
#   when the length does not fit; the plain names are copies, the starred one a view of the List)
# - `xs[i] = v` while `ref y = xs[j]` is live (y re-reads its place); a bare `raise` in `except`


def validate(v: Int) raises -> Int:
    if v < 0:
        raise Error("negative")
    return v


def reraise(v: Int) raises:
    try:
        _ = validate(v)
    except e:
        raise


def main() raises:
    var x = var y = var z = "Hello"
    print(x, y, z)
    ref a = var b = var c = "Hi"
    a = "World"
    print(a, b, c)
    var (p, q) = (1, 2)
    print(p, q)
    var values: List[Int] = [1, 2, 3, 4]
    var [first, *mid, last] = values
    print(first, len(mid), mid[0], mid[1], last)
    var short: List[Int] = [1]
    try:
        var [u, v, *rest] = short
        print(u, v, len(rest))
    except e:
        print("error:", e)
    var my_list = [10, 20, 30, 40]
    ref r = my_list[3]
    my_list[3] = 77
    print(r)
    try:
        reraise(-1)
    except e:
        print("re-raised:", e)
