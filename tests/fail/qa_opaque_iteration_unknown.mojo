# expect-stage: verus
# expect-error: assertion failed
# expect-mojo: 15
# check-flags: --wrapping
# The items of an opaque collection are unconstrained: the sum cannot be proved, though Mojo prints 1.
from std.collections import Deque


def main() raises:
    var d = Deque[Int]()
    d.append(1)
    var t = 0
    for v in d:
        t += v
    prove(t == 1)
    print(t)
