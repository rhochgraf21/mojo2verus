# expect-error: repeated member type
# expect-stage: translate
from std.utils import Variant


def f(v: Variant[Int, Int]) -> Bool:
    return v.isa[Int]()
