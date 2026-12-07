# Phase C, step 2: an unmodeled stdlib struct (Deque) is an opaque type. Its initializers and methods come from the
# stdlib source and have no specification; `len(d)` calls `__len__`; `.copy()` is an opaque copy, and a user struct
# holding one is copyable. The default `capacity = Self.default_capacity` is a placeholder, so the run stops there
# and is "not comparable".
from std.collections import Deque


@fieldwise_init
struct Holder(Copyable):
    var q: Deque[Int]
    var n: Int


def main() raises:
    var d = Deque[Int]()
    d.append(1)
    d.appendleft(0)
    print(len(d))
    var x = d.popleft()
    print(x)
    var e = d.copy()
    e.append(2)
    var h = Holder(d^, 3)
    var h2 = h.copy()
    print(h2.n, len(e))
