# expect-error: while it is borrowed
from std.collections import Dict


def zero(mut d: Dict[Int, Int]):
    for k in d:
        d[k] = 0
