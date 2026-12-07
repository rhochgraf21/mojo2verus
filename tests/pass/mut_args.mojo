@requires(x < 100)
@ensures(x == old(x) + 1)
def bump(mut x: Int):
    x += 1


@ensures(a == old(b) and b == old(a))
def swap(mut a: Int, mut b: Int):
    var t = a
    a = b
    b = t


@requires(n >= 0 and n < 1000)
@ensures(r == 2 * n)
def double(n: Int, out r: Int):
    r = n + n


def main():
    var p = 1
    var q = 2
    swap(p, q)
    bump(p)
    var d = double(21)
    print(p, q, d)
