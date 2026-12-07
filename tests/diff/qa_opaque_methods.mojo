# A method of a modeled type (List, Dict, Set, Optional, String) that has no model of its own is an opaque call
# of its real signature: proofs assume nothing about its result, a `mut self` method may change the receiver
# arbitrarily, and a run stops "not comparable" when it reaches one (here, at `reverse`).
from std.collections import Set


def main():
    var st: Set[Int] = {1, 2}
    var o = Optional(5)
    print("before", len(st))
    if len(st) > 5:
        print(st.issubset({1, 2, 3}), len(st.union({3})), o.take())
    var xs: List[Int] = [3, 1, 2]
    xs.reverse()
    if len(xs) > 0:  # (the list may be any value after the opaque call)
        print(xs[0])
