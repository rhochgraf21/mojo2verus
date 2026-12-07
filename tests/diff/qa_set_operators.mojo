# check-flags: --wrapping
# Set operators and methods (|, &, -, ^, the in-place forms, <=, <, >=, >, ==, union, issubset, isdisjoint, ...)
# as the stdlib's own bodies: the result's iteration order is Mojo's (Int and String elements).
from std.collections import Set


def show(s: Set[Int]):
    var line = String("")
    for v in s:
        line += String(v) + " "
    print("{", line, "}")


def show_s(s: Set[String]):
    var line = String("")
    for v in s:
        line += v + " "
    print("{", line, "}")


def main():
    var a: Set[Int] = {5, 1, 3, 2}
    var b: Set[Int] = {4, 3, 2, 9}
    show(a | b)
    show(a & b)
    show(a - b)
    show(a ^ b)
    show(b | a)
    print(a <= b, a >= b, a < (a | b), (a | b) > b, a == b, a != b, (a & b) == (b & a))
    print(a.issubset(a | b), a.issuperset(a & b), a.isdisjoint(b), (a - b).isdisjoint(b))
    show(a.union(b))
    show(a.intersection(b))
    show(a.difference(b))
    show(a.symmetric_difference(b))
    var c = a.copy()
    c |= b
    show(c)
    c &= a
    show(c)
    c -= b
    show(c)
    c ^= b
    show(c)
    var big: Set[Int] = {1, 2, 3, 4, 5, 6}
    var small: Set[Int] = {6, 2}
    big &= small
    show(big)
    var x: Set[String] = {"b", "a", "c"}
    var y: Set[String] = {"c", "d"}
    show_s(x | y)
    show_s(x & y)
    show_s(x - y)
    show_s(x ^ y)
    print(x <= y, x == x, x != y)
