# expect-stage: verus
# An opaque type's methods have no specification: after `append`, nothing is known about the Deque's length.
from std.collections import Deque


def main():
    var d = Deque[Int]()
    d.append(1)
    var n = len(d)
    assert n == 1
