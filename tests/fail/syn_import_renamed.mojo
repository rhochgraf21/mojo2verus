# expect-stage: translate
# expect-error: (`Deque` from `std.collections`) is not modeled
# A renamed import of an unmodeled stdlib type is rejected where it is used (a renamed function is opaque under its
# new name; a renamed type is not handled yet).
from std.collections import Deque as Q


def main():
    var q = Q[Int]()
    print(len(q))
