# expect-error: precondition not satisfied
from std.utils import Variant

comptime IB = Variant[Int, Bool]


def first(v: IB) -> Int:
    return v[Int]
