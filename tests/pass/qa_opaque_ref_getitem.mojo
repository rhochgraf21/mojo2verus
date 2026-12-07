# check-flags: --wrapping
# An opaque stdlib struct's `ref self -> ref` method (Deque.__getitem__) is read as a copy of an opaque value.
from std.collections import Deque


def main() raises:
    var d = Deque[Int]()
    d.append(1)
    d.appendleft(0)
    var a = d[0]
    print(len(d), a, d.pop())
