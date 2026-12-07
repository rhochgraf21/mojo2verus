# check-flags: --wrapping
# Iterating an opaque stdlib collection (Deque, LinkedList): an opaque List of its items, read-only.
from std.collections import Deque, LinkedList


def main() raises:
    print("start")
    var d = Deque[Int]()
    d.append(1)
    var t = 0
    for v in d:
        t += v
    var l = LinkedList[Int]()
    for v in l:
        t += v
    print(t)
