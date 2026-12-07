# Observed on Mojo 1.2.0 (found by tests/qa/fuzz.py): the `else` block of `for ... in range(...)` is skipped when
# the program is optimized (`mojo run`, `mojo build`); `mojo build -O0` runs it. Python semantics (and the loop's
# own `break`-free exit) say every `else` below must print.
# Output of `mojo run`: D1, D2 and D3 are missing (constant bounds); D4 (a runtime bound), E1 (a step), L (a List
# loop), W (a while loop) and M print. Which loops lose the block depends on the surrounding code: in fuzz seed 0 a
# `range(3)` loop in `main` lost it. Output of `mojo build -O0`: every line.
def d1():
    var s = 0
    for i in range(3):
        s += i
    else:
        print("D1", s)


def d2():
    for i in range(3):
        if i == 9:
            break
    else:
        print("D2")


def d3():
    for i in range(0):
        pass
    else:
        print("D3")


def d4(n: Int):
    for i in range(1, n):
        pass
    else:
        print("D4")


def e1():
    for i in range(0, 6, 2):
        pass
    else:
        print("E1")


def l1():
    var xs: List[Int] = [1, 2]
    for x in xs:
        pass
    else:
        print("L")


def w1():
    var k = 0
    while k < 3:
        k += 1
    else:
        print("W")


def main():
    d1()
    d2()
    d3()
    d4(3)
    e1()
    l1()
    w1()
    for i in range(2):
        print("main", i)
    else:
        print("M")
