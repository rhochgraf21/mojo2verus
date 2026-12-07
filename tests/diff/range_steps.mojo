# Differential test of range() with literal steps over a grid of bounds (steps must be literals).
@requires(-10 <= lo and lo <= 10 and -10 <= hi and hi <= 10)
def show2(lo: Int, hi: Int):
    var n = 0
    var last = -100
    for i in range(lo, hi, 2):
        invariant(0 <= n and n <= i - lo)
        n += 1
        last = i
    print(2, lo, hi, n, last)


@requires(-10 <= lo and lo <= 10 and -10 <= hi and hi <= 10)
def show3n(lo: Int, hi: Int):
    var n = 0
    var last = -100
    for i in range(lo, hi, -3):
        invariant(0 <= n and n <= lo - i)
        n += 1
        last = i
    print(-3, lo, hi, n, last)


@requires(-10 <= lo and lo <= 10 and -10 <= hi and hi <= 10)
def show1n(lo: Int, hi: Int):
    var n = 0
    var last = -100
    for i in range(lo, hi, -1):
        invariant(0 <= n and n <= lo - i)
        n += 1
        last = i
    print(-1, lo, hi, n, last)


@requires(-10 <= lo and lo <= 10 and -10 <= hi and hi <= 10)
def grid(lo: Int, hi: Int):
    show2(lo, hi)
    show3n(lo, hi)
    show1n(lo, hi)


def main():
    for lo in range(-4, 5, 4):
        for hi in range(-4, 5, 4):
            grid(lo, hi)
    var c = 0
    for i in range(0, 10, 0):
        c += 1
    print("zero step iterations", c)
