# expect-stage: translate
# expect-error: subscript assignment
# check-flags: --wrapping
# A write through an opaque struct's ref-returning method (subscript) would be lost on the copy the read model uses,
# so a proof that the element is unchanged could verify while Mojo changes it: rejected.
from std.collections import Deque


def main() raises:
    var d = Deque[Int]()
    d.append(1)
    var a = d[0]
    d[0] = 5
    var b = d[0]
    prove(a == b)
