# expect-stage: translate
# expect-error: unsupported assignment target
# check-flags: --wrapping
# A write through an opaque struct's ref-returning method (method) would be lost on the copy the read model uses,
# so a proof that the element is unchanged could verify while Mojo changes it: rejected.
from std.collections import Deque


@fieldwise_init
struct P(Copyable, Movable, ImplicitlyCopyable):
    var x: Int

    def bump(mut self):
        self.x += 1


def main() raises:
    var d = Deque[P]()
    d.append(P(1))
    var a = d[0].x
    d[0].bump()
    prove(d[0].x == a)
