# expect-error: cannot call function that may raise
# expect-stage: mojo
# Set.remove raises KeyError for a missing element; a non-raising function must handle it.
from std.collections import Set


def drop(mut s: Set[Int], x: Int):
    s.remove(x)
