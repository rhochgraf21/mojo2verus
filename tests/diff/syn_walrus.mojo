# check-flags: --wrapping
# Walrus `:=`: assigns an already declared variable inside a condition, evaluated exactly where Mojo evaluates
# it (`m` stays 0: the right side of a false `and` is not evaluated). In a `while` condition the variable is not
# read after the loop: Mojo cannot build that.
def f(x: Int) -> Int:
    print("f", x)
    return x * 2


def main():
    var xs = [5, 60, 7]
    var n: Int
    if (n := len(xs)) > 2:
        print("big", n)
    print(n)
    var m = 0
    var k = 0
    if n < 0 and (m := f(1)) > 0:
        print("no")
    elif (k := f(3)) > 5:
        print("k", k)
    print(m, k)
    var i = 0
    var v = 0
    while (v := i) < 4:
        decreases(4 - i)
        print(v)
        i += 1
    print(i)
