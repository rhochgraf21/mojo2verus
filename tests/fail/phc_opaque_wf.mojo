# expect-stage: translate
# expect-error: only values
# An opaque type instantiated with a struct that has an invariant (@wf): proofs would assume the invariant of the
# value `popleft` returns, which nothing establishes. Rejected.
from std.collections import Deque


@wf(self.v >= 0)
@fieldwise_init
struct Pos(Copyable, Movable):
    var v: Int


def main() raises:
    var d = Deque[Pos]()
    d.append(Pos(1))
    var p = d.popleft()
    print(p.v)
