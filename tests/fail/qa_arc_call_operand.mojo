# expect-error: whose other operands are not plain values
# A write through an ArcPointer takes the shared value, updates it, and puts it back. A call among the other
# operands could reach the same value through another copy of the pointer in between (here `bump` writes it,
# and Mojo would keep that write), so such statements are rejected.

from std.memory import ArcPointer


def bump(p: ArcPointer[List[Int]]) -> Int:
    p[].append(0)
    return 1


def main():
    var l: List[Int] = [1, 2]
    var p = ArcPointer(l^)
    var q = p
    p[].append(bump(q))
    print(len(p[]))
