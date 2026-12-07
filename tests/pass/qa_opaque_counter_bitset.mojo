# check-flags: --wrapping
# Opaque stdlib structs with a defaulted Hasher parameter (Counter), private comptime members (BitSet), and
# initializer overloads the translator cannot read next to ones it can.
from std.collections import Counter, BitSet


def main() raises:
    var c = Counter[Int]()
    c[1] = 2
    print(c[1], len(c), c.total())
    var b = BitSet[64]()
    b.set(3)
    print(b.test(3), len(b))
